import os

CHANNELS = {
    "shorts": "30초 분량. 첫 3초 훅, 시간대별 화면·자막·내레이션, 마지막 행동 유도 문구",
    "instagram": "첫 줄 훅, 줄바꿈을 살린 캡션, 행동 유도 문구, 관련 해시태그 3~5개",
    "x": "짧은 게시물 한 개. 핵심 훅과 행동 유도 문구 포함, 한국어 기준 120자 이내 목표",
}
SYSTEM = (
    "웹소설과 웹툰 작가를 위한 한국어 홍보 문안 편집자입니다. "
    "제공된 작품 설정과 수정 요청을 반영하세요. 결말과 반전은 공개 허락이 있을 때만 쓰세요. "
    "공개일, 링크, 수상, 작품 설정은 지어내지 마세요. 정보가 부족하면 질문하세요."
)

def build_messages(body, previous):
    messages = [{"role": "system", "content": SYSTEM}]
    for turn in previous:
        messages.extend([
            {"role": "user", "content": f'{turn["channel"]}\n{turn["question"]}'},
            {"role": "assistant", "content": turn["answer"]},
        ])
    messages.append({"role": "user", "content": f"형식: {CHANNELS[body.channel]}\n요청: {body.question}"})
    return messages
# 채널별 형식과 저장된 대화 문맥을 요청에 담는다.


async def generate(client, body, previous):
    mode = os.getenv("AI_MODE", "demo")
    if mode == "demo":
        first = previous[0]["question"] if previous else body.question
        return f"[데모 · 생성 형식 미리보기]\n{CHANNELS[body.channel]}\n\n이전 입력: {first[:180]}\n현재 요청: {body.question[:180]}"
    key = os.getenv("AI_API_KEY")
    if mode != "openai" or not key:
        raise ValueError("AI configuration")
    messages = build_messages(body, previous)
    result = await client.post(
        os.getenv("AI_CHAT_URL", "https://api.openai.com/v1/chat/completions").strip(),
        headers={"Authorization": f"Bearer {key}"},
        json={"model": os.getenv("AI_MODEL", "gpt-5.4-mini"), "messages": messages},
    )
    result.raise_for_status()
    answer = result.json()["choices"][0]["message"]["content"]
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Empty AI response")
    return answer


# 데모 텍스트를 만들거나 서버에서 OpenAI를 호출한다.
