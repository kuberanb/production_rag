
from uuid import UUID
from shared.database import get_pool


async def create_conversation(
        user_id:UUID,
        title:str| None = None
):

    pool = get_pool()


    query = """
        INSERT INTO conversations (user_id, title)
        VALUES ($1, $2)
        RETURNING
            id,
            user_id,
            title,
            summary,
            created_at,
            updated_at
    """

    async with pool.acquire() as connection:
        conversation = await connection.fetchrow(
            query,
            user_id,
            title
        )

    return dict(conversation)

async def get_conversation(
        conversation_id :UUID,
        user_id: UUID
) ->dict |  None :

    pool = get_pool()

    query = """
        SELECT
            id,
            user_id,
            title,
            summary,
            created_at,
            updated_at
        FROM conversations
        WHERE id = $1
         
          AND user_id = $2
    """

    async with pool.acquire() as connection:
        conversation = await connection.fetchrow(
            query,
            conversation_id,
            user_id,
        )

        return dict(connection) if conversation else None


async def save_message(
        conversation_id:UUID,
        user_id:UUID,
        role:str,
        content:str
) -> dict:

    if role not in ("user", "assistant", "tool"):
        raise ValueError("Invalid message role")

    if not content or not content.strip():
        raise ValueError("Message content cannot be empty")

    pool = get_pool()

    insert_query = """
        INSERT INTO messages (
            conversation_id,
            role,
            content
        )
        SELECT id, $3, $4
        FROM conversations
        WHERE id = $1
          AND user_id = $2
        RETURNING
            id,
            conversation_id,
            role,
            content,
            created_at
    """

    update_query = """
        UPDATE conversations
        SET updated_at = NOW()
        WHERE id = $1
          AND user_id = $2
    """

    async with pool.acquire() as connection:
        async with connection.transaction():

            message = await connection.fetchrow(
                insert_query,
                conversation_id,
                user_id,
                role,
                content,
            )

            if message is None:
                raise ValueError("Conversation not found")

            await connection.execute(
                update_query,
                conversation_id,
                user_id,
            )
        return dict(message)

async def get_recent_messages(
        conversation_id:UUID,
        user_id:UUID,
        limit:int = 15,
)-> list[dict]:

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    pool = get_pool()

    query = """
        SELECT
            m.id,
            m.conversation_id,
            m.role,
            m.content,
            m.created_at
        FROM messages AS m
        JOIN conversations AS c
            ON c.id = m.conversation_id
        WHERE c.id = $1
          AND c.user_id = $2
        ORDER BY m.created_at DESC, m.id DESC
        LIMIT $3
    """

    async with pool.acquire() as connection:
        messages = await connection.fetch(
            query,
            conversation_id,
            user_id,
            limit,
        )

        # The database returns newest first.
        # Reverse to return chronological order.
        return [
            dict(message)
            for message in reversed(messages)
        ]

async def delete_conversation(
    conversation_id: UUID,
    user_id: UUID,
) -> bool:

    pool = get_pool()

    query = """
        DELETE FROM conversations
        WHERE id = $1
          AND user_id = $2
    """

    async with pool.acquire() as connection:
        result = await connection.execute(
            query,
            conversation_id,
            user_id,
        )

        return result == "DELETE 1"


            







    

    
