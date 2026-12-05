import uasyncio as asyncio


async def main():
    """Print a Phase 0 heartbeat without blocking the event loop."""
    while True:
        print("Projet10 boot OK")
        await asyncio.sleep_ms(1000)


asyncio.run(main())
