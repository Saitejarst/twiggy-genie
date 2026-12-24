
from agent.llm import ask_llm
from agent.prompts import SYSTEM_PROMPT, build_user_prompt


user_request = """
I want spicy vegetarian food under 300 rupees.
No peanuts. I am in Bengaluru.
"""

prompt = SYSTEM_PROMPT + "\n\n" + build_user_prompt(user_request)

response = ask_llm(prompt)

print("\nGENIE RESPONSE")
print("=" * 50)
print(response)

