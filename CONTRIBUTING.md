# Code composition

Use these two BYU guides as the project's standard for readable, maintainable
code:

- [CS 111 composition guide][cs111]
- [ACME code quality guide][acme]

## Guidelines

- Give functions one clear responsibility. Reuse shared logic rather than
  copying it.
- Choose names that communicate purpose. Use `snake_case` for Python functions
  and variables, and `CamelCase` for classes.
- Indent Python and JavaScript with four spaces.
- Keep lines under 80 characters, including in documents. Make exceptions only
  for links, data, and literal text, such as the system prompt.
- Separate longer functions into blocks, with a comment that says what each
  block is for. Don't comment every line.
- Start every function with a docstring. Explain the purpose, not the
  mechanics.
- Remove unused variables, unused imports, and debug prints. The `print` calls
  that remain are the output of a command.
- Follow each language's own conventions. JavaScript keeps its `camelCase` and
  semicolons.

Don't change a task, a grader, or the system prompt as part of a style edit.
Any of those can change the results.

## Before you submit a change

Run the tests and the style checker. Flake8 isn't in `requirements.txt`, so
install it first:

```bash
python -m pip install flake8
python -m flake8 evals scripts tests
python -m pytest
```

[cs111]: https://cs111.byu.edu/archives/fa22/articles/composition/
[acme]: https://labs.acme.byu.edu/StudentResources/CodeQuality/CodeQuality.html
