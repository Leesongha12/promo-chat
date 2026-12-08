-- Replace writer01 with the assessment account. Run against the local SQLite DB.
SELECT users.username, chats.id, chats.created_at, chats.channel,
       chats.question, chats.answer
FROM chats
JOIN users ON chats.user_id = users.id
WHERE users.username = 'writer01'
ORDER BY chats.id DESC
LIMIT 10;
