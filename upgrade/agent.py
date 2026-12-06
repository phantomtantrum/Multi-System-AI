# agent.py — версія з уроку 3 (з інструментами, без обрізання історії)
import anthropic

client = anthropic.Anthropic()        # ключ береться з ANTHROPIC_API_KEY
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 8192


def text_of(response) -> str:
    return "".join(b.text for b in response.content if b.type == "text")


def tool(description: str, **params: str):
    """@tool("Опис", city="Назва міста") — описує функцію для Claude."""
    def wrap(fn):
        fn.schema = {
            "name": fn.__name__,
            "description": description,
            "input_schema": {
                "type": "object",
                "properties": {p: {"type": "string", "description": d}
                               for p, d in params.items()},
                "required": list(params),
            },
        }
        return fn
    return wrap


class Agent:
    def __init__(self, name, instructions, tools=None, max_steps=10, verbose=True):
        self.name = name
        self.instructions = instructions
        self.tools = {fn.__name__: fn for fn in (tools or [])}
        self.max_steps = max_steps
        self.verbose = verbose
        self.history = []

    def run(self, message: str) -> str:
        self.history.append({"role": "user", "content": message})
        extra = {"tools": [fn.schema for fn in self.tools.values()]} if self.tools else {}

        for _ in range(self.max_steps):
            response = client.messages.create(
                model=MODEL, max_tokens=MAX_TOKENS,
                system=self.instructions, messages=self.history, **extra)
            self.history.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "tool_use":
                return text_of(response)

            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                if self.verbose:
                    print(f"  [{self.name}] -> {block.name}({block.input})")
                try:
                    result, is_error = self.tools[block.name](**block.input), False
                except Exception as e:
                    result, is_error = f"Помилка: {e}", True
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": str(result), "is_error": is_error})

            self.history.append({"role": "user", "content": results})

        return "Зупинено: перевищено ліміт кроків."

    def reset(self):
        self.history = []
