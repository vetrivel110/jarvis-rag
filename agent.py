"""Experimental standalone LiveKit/Google voice agent, independent of the RAG pipeline.
Run: python agent.py start
Install optional dependencies from requirements-voice.txt."""
import sys
from pathlib import Path

from utils.config import load_settings

load_settings()

try:
    from livekit import agents, rtc
    from livekit.agents import AgentServer, AgentSession, Agent, room_io
    from livekit.plugins import google, noise_cancellation
    LIVEKIT_AVAILABLE = True
except ImportError as e:
    LIVEKIT_AVAILABLE = False
    LIVEKIT_ERROR = str(e)

if not LIVEKIT_AVAILABLE:
    print("=" * 55)
    print("  ERROR: LiveKit not installed")
    print("=" * 55)
    print(f"  {LIVEKIT_ERROR}")
    print()
    print("  To install, run in your venv:")
    print('  pip install "livekit-agents[google]~=1.3"')
    print("  pip install livekit-plugins-noise-cancellation~=0.2")
    print()
    print("  Then run: python agent.py start")
    print("=" * 55)
    sys.exit(1)


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=(
            "You are JARVIS, a helpful voice AI assistant. "
            "Be concise and clear since this is a voice interface. "
            "Start by speaking in English unless the user switches languages."
        ))


server = AgentServer()


@server.rtc_session()
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            model="gemini-2.0-flash-exp",
            voice="Puck",
            temperature=0.8,
            instructions="You are JARVIS, a helpful voice assistant.",
        )
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    await session.generate_reply(
        instructions="Greet the user warmly and offer your assistance."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)
