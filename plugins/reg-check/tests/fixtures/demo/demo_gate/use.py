"""One gateway call site for the inventory scan."""

ROLE = "extract"


async def extract(gateway):
    return await gateway.run(ROLE, instructions="", user_text="", output_type=dict)
