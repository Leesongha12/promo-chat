import re
import struct
import zlib
from io import BytesIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

import olefile
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

MAX_UPLOAD_MB = 25
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
MAX_BODY_BYTES = 12 * 1024 * 1024
REPORT_LIMIT = 12_000
HWP_LONG_CONTROLS = frozenset((*range(1, 10), 11, 12, *range(14, 24)))
HWP_SPACING = {9: "\t", 10: "\n", 24: "-", 30: " ", 31: " "}


class DocumentError(ValueError):
    """시놉시스 입력 화면에 표시할 문서 오류."""


def xml_paragraphs(data):
    root = ElementTree.fromstring(data, forbid_dtd=True)
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "p":
            continue
        parts = []
        stack = list(reversed(node))
        while stack:
            item = stack.pop()
            tag = item.tag.rsplit("}", 1)[-1]
            if tag == "p":
                continue
            if tag == "t":
                parts.append(item.text or "")
            elif tag in {"br", "lineBreak", "cr"}:
                parts.append("\n")
            elif tag == "tab":
                parts.append("\t")
            stack.extend(reversed(item))
            if tag in {"br", "lineBreak", "cr", "tab"} and item.tail:
                parts.append(item.tail)
        yield "".join(parts)


# 문단의 글자와 줄바꿈을 읽고 중첩 문단은 자체 순회에서 한 번만 처리한다.


def zip_paragraphs(data, kind):
    pattern = r"word/document\.xml" if kind == "docx" else r"Contents/section(\d+)\.xml"
    with ZipFile(BytesIO(data)) as archive:
        sections = [
            (int(match[1]) if kind == "hwpx" else 0, entry)
            for entry in archive.infolist()
            if (match := re.fullmatch(pattern, entry.filename))
        ]
        if not sections or sum(entry.file_size for _, entry in sections) > MAX_BODY_BYTES:
            raise DocumentError("문서 본문이 없거나 너무 큽니다.")
        for _, entry in sorted(sections, key=lambda section: section[0]):
            if entry.flag_bits & 1:
                raise DocumentError("암호를 해제한 문서를 선택해 주세요.")
            yield from xml_paragraphs(archive.read(entry))


# DOCX와 HWPX 파일의 본문 XML만 열고 이미지나 첨부 개체는 읽지 않는다.


def hwp_paragraphs(stream):
    offset = 0
    while offset < len(stream):
        header = struct.unpack_from("<I", stream, offset)[0]
        offset += 4
        size = header >> 20
        if size == 0xFFF:
            size = struct.unpack_from("<I", stream, offset)[0]
            offset += 4
        end = offset + size
        if end > len(stream):
            raise DocumentError("한글 문단 기록이 손상되었습니다.")
        if header & 0x3FF == 67:
            text = bytearray()
            while offset < end:
                char = struct.unpack_from("<H", stream, offset)[0]
                width = 16 if char in HWP_LONG_CONTROLS else 2
                if offset + width > end:
                    raise DocumentError("한글 문단의 문자 정보가 손상되었습니다.")
                if char > 31:
                    text.extend(stream[offset:offset + 2])
                elif char in HWP_SPACING:
                    text.extend(HWP_SPACING[char].encode("utf-16-le"))
                offset += width
            yield text.decode("utf-16-le").strip()
        offset = end


# 한글 5.0 본문에서 문단 텍스트 레코드만 찾아 제어 문자와 일반 문자를 구분한다.


def read_hwp(data):
    with olefile.OleFileIO(BytesIO(data)) as document:
        with document.openstream("FileHeader") as header_stream:
            header = header_stream.read(40)
        if len(header) != 40 or not header.startswith(b"HWP Document File") or header[35] != 5:
            raise DocumentError("한글 5.0 형식의 HWP 또는 HWPX 파일을 선택해 주세요.")
        flags = struct.unpack_from("<I", header, 36)[0]
        if flags & 0x516:
            raise DocumentError("암호·보안·배포용 설정을 해제한 한글 문서를 선택해 주세요.")
        sections = [
            (int(match[1]), path)
            for path in document.listdir()
            if len(path) == 2 and path[0] == "BodyText" and (match := re.fullmatch(r"Section(\d+)", path[1]))
        ]
        remaining = MAX_BODY_BYTES
        for _, path in sorted(sections):
            if document.get_size(path) > MAX_UPLOAD_BYTES:
                raise DocumentError("한글 본문이 너무 큽니다.")
            with document.openstream(path) as section:
                raw = section.read()
            if flags & 1:
                decoder = zlib.decompressobj(-zlib.MAX_WBITS)
                raw = decoder.decompress(raw, remaining + 1)
                if not decoder.eof:
                    raise DocumentError("한글 본문이 너무 크거나 압축이 손상되었습니다.")
            remaining -= len(raw)
            if remaining < 0:
                raise DocumentError("한글 본문이 너무 큽니다.")
            yield from hwp_paragraphs(raw)


# 암호가 없는 한글 5.0 본문 구역을 순서대로 읽고 압축 크기를 제한한다.


def extract_text(data, kind):
    try:
        paragraphs = read_hwp(data) if kind == "hwp" else zip_paragraphs(data, kind)
        text = "\n".join(paragraphs).strip()
    except (BadZipFile, OSError, ParseError, DefusedXmlException, UnicodeError, struct.error,
            zlib.error, RuntimeError, NotImplementedError, OverflowError) as error:
        raise DocumentError("문서를 읽을 수 없습니다. 파일이 손상되었거나 보호 설정이 있는지 확인해 주세요.") from error
    if not text:
        raise DocumentError("문서에서 읽을 본문 글자를 찾지 못했습니다.")
    return {"text": text[:REPORT_LIMIT], "truncated": len(text) > REPORT_LIMIT}
