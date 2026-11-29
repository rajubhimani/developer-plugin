"""Print the one-line reminder that a SessionStart hook adds to a session.

A skill loads only when the model picks it, and for a very small code request it sometimes answers
without picking any. This line makes the language guide a standing instruction. Keep it short: every
session pays for it. `make evals` measures whether it works.
"""

NOTE = ("developer-plugin: before writing or editing code, even a few lines, load the "
        "developer-plugin:languages skill and read the guide for that language.")

if __name__ == "__main__":
    print(NOTE)
