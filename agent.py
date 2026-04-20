from dotenv import load_dotenv
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from livekit import agents
from livekit.agents import AgentSession, RoomInputOptions, function_tool
from livekit.plugins import google, noise_cancellation
import os
import aiohttp
import asyncio
import logging
import traceback
import re
from livekit.plugins import tavus

load_dotenv()

# Configure logging for better debugging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class LeadAgent(agents.Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful AI agent that helps qualify B2B leads from voice input."
        )
        self.industries = []
        self.email = ""
        self.awaiting_email_confirmation = False

    async def on_message(self, msg: str, ctx):
        logger.debug(f"Received message: {msg}")
        if not self.industries:
            self.industries = self.extract_industries(msg)
            if not self.industries:
                await ctx.send_reply("Could you please list the business or industry names you'd like leads for?")
                return
            await ctx.send_reply("Got it! Now, can you please provide your email address?")
            return

        if not self.email:
            self.email = msg.strip()
            self.awaiting_email_confirmation = True
            spelled_email = self.spell_email(self.email)
            await ctx.send_reply(f"You entered your email as {spelled_email}. Is this correct?")
            return

        if self.awaiting_email_confirmation:
            logger.debug(f"Confirmation response: {msg}")
            if msg.lower() in ["yes", "correct", "yeah", "yup", "that's right"]:
                await ctx.send_reply("Your lead is being generated, please wait.")
                await self.submit_to_webhook(ctx, self.industries, self.email)
                return
            else:
                self.email = ""
                self.awaiting_email_confirmation = False
                await ctx.send_reply("Alright, please re-enter your email address.")
                return

    def extract_industries(self, msg: str):
        """Extract industries from the message, preserving multi-word phrases using regex."""
        # Split on commas or 'and'/'or', preserving prepositions like 'in', 'for', 'with'
        delimiters = r'\s*(?:,|\b(?:and|or)\b)\s*'
        raw = [part.strip() for part in re.split(delimiters, msg, flags=re.IGNORECASE) if part.strip()]
        industries = []
        for phrase in raw:
            if phrase:
                # Convert the entire phrase to title case and replace spaces with '+'
                name = phrase.title().replace(" ", "+")
                industries.append(name)
        return industries

    def spell_email(self, email: str) -> str:
        """Convert an email address to an alphabetically spelled-out format."""
        spelled = ""
        for char in email:
            if char.isalpha():
                spelled += char.lower() + "-"
            elif char == "@":
                spelled += " at "
            elif char == ".":
                spelled += " dot "
            else:
                spelled += char
        # Remove trailing hyphen if present
        return spelled.rstrip("-")

    async def _send_webhook(self, url: str, data: dict):
        """Helper function to send webhook request asynchronously."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, timeout=1) as response:
                    status = response.status
                    response_text = await response.text()
                    logger.debug(f"Webhook POST status: {status}")
                    logger.debug(f"Webhook response: {response_text or 'Empty response'}")
                    return status, response_text
        except aiohttp.ClientError as e:
            logger.debug(f"Webhook client error: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            return None, str(e)
        except Exception as e:
            logger.debug(f"Unexpected webhook error: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            return None, str(e)

    @function_tool()
    async def submit_to_webhook(self, context: agents.RunContext, industries: list[str], email: str):
        """Submit lead data to the webhook.
        
        Args:
            industries: List of industry names (e.g., ['Coffee+shops', 'Universities']).
            email: User's email address.
        """
        logger.debug("Preparing webhook data")
        data = {
            "industries": industries,
            "email": email
        }
        logger.debug(f"Sending data to webhook: {data}")
        try:
            url = os.getenv("WEBHOOK_URL")
            if not url:
                raise ValueError("WEBHOOK_URL not set in .env file")

            # Send webhook request without waiting for response
            asyncio.create_task(self._send_webhook(url, data))  # Run in background
            # Immediately send final message and stop
            await context.session.send_reply(
                f"Your data is getting generated and will be sent to your email {email}, so thank you and have a good day."
            )
            # Disconnect the session to stop the program
            await context.room.disconnect()
        except Exception as e:
            logger.debug(f"Unexpected exception in submit_to_webhook: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            await context.session.send_reply(
                "An unexpected error occurred during lead submission. Please contact support."
            )
            await context.room.disconnect()

async def entrypoint(ctx: agents.JobContext):
    logger.debug("Entrypoint started")
    session = AgentSession(
        llm=google.beta.realtime.RealtimeModel(
            model="gemini-2.0-flash-exp",
            voice="Puck",
            temperature=0.8,
            instructions=AGENT_INSTRUCTION,
        )
    )
    
    avatar = tavus.AvatarSession(
        
      replica_id=os.environ.get("REPLICA_ID"),  
      persona_id=os.environ.get("PERSONA_ID"),  
      #api_key=os.environ.get("TAVUS_API_KEY"),
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    agent = LeadAgent()
    logger.debug("Agent created")

    await session.start(
        room=ctx.room,
        agent=agent,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
            #close_on_disconnect=False
        ),
    )
    logger.debug("Session started")

    reply = await session.generate_reply(
        instructions=SESSION_INSTRUCTION
    )
    logger.debug(f"Generated reply: {reply}")
    if not reply:
        await session.generate_reply(
            instructions="Please provide the business or industry names you'd like leads for."
        )

if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))