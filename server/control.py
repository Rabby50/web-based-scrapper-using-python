import asyncio


class RunCancelled(Exception):
    pass


class RunControl:
    def __init__(self):
        self._go = asyncio.Event()
        self._go.set()
        self.cancelled = False

    def pause(self):
        self._go.clear()

    def resume(self):
        self._go.set()

    def cancel(self):
        self.cancelled = True
        self._go.set()

    async def checkpoint(self):
        """Proti step-er aage call hoy: pause thakle ekhane atke thake."""
        await self._go.wait()
        if self.cancelled:
            raise RunCancelled()

    async def wait_for_resume(self):
        self._go.clear()
        await self._go.wait()
        if self.cancelled:
            raise RunCancelled()
