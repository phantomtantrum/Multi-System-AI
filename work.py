from platform import system 
from agent import Agent
import anthropic
from anthropic import Anthropic
from anthropic.resources.messages import messages

programmer = Agent("programmer", "Ти сеньйор програміст. Пиши зрозумілий код та пояснюй його.")

while True:
    text = input("[~]phntmch: ")
    if text.lower() in ("exit", "quit"):
        break
    print("Agent: ", programmer.run(text))