class AIProvider:
    async def generate(self, message, **kwargs):
        raise NotImplementedError

    async def generate_stream(self, message, **kwargs):
        """Fallback compatível para provedores que ainda não oferecem streaming."""
        response = await self.generate(message, **kwargs)
        if response:
            yield response
