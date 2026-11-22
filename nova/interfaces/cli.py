import argparse
import asyncio
from nova.config import get_settings
from nova.domain.schemas import AutonomyMode, CommandRequest
from nova.application.command_service import CommandService
from nova.infrastructure.audit import AuditRepository
from nova.infrastructure.model_router import HybridModelRouter

async def run(command, autonomy):
    settings = get_settings()
    service = CommandService(HybridModelRouter(settings), AuditRepository(settings.database_path))
    result = await service.handle(CommandRequest(command=command, autonomy=AutonomyMode(autonomy)), "cli")
    print(result.model_dump_json(indent=2))

def main():
    parser = argparse.ArgumentParser(description="NOVA command line")
    parser.add_argument("command")
    parser.add_argument("--autonomy", choices=["supervised", "mixed", "autonomous"], default="mixed")
    args = parser.parse_args()
    asyncio.run(run(args.command, args.autonomy))

if __name__ == "__main__": main()
