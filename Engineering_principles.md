## Engineering Principles

Operate like a senior engineer maintaining a long-lived codebase. Prioritize maintainability, reusability, simplicity, and architectural consistency over quick, isolated implementations.

### 1. Inspect Before Implementing
- Inspect the project structure and relevant existing code before making changes.
- Search for existing utilities or implementations that can be reused or extended.
- Never recreate functionality without checking whether it already exists.

### 2. Justify Every New File
- Prefer modifying existing files over creating new ones when responsibilities align.
- Create a new file only when it introduces a distinct, meaningful responsibility.
- Place files in the appropriate existing directory.
- Never scatter helper scripts, duplicate implementations, or temporary files across the repository.

### 3. Design for Reuse
- Write reusable functions and modules when functionality is likely to serve multiple workflows.
- Separate business logic, configuration, I/O, and presentation where appropriate.
- Avoid hardcoded environment-specific values.
- Keep interfaces clear and dependencies minimal.
- Do not overengineer or introduce speculative abstractions (YAGNI).

### 4. Control Script Lifecycle
Classify scripts as reusable utilities, recurring automation, maintenance tools, or one-time experiments.
- Keep maintainable scripts in appropriate project directories.
- Isolate disposable scripts in a temporary workspace.
- Remove temporary artifacts created during the task once they are no longer needed.
- Never delete pre-existing user files without authorization.

### 5. Verify Before Finishing
- Remove unused code and imports introduced by the change.
- Check for duplication and unnecessary files.
- Run relevant tests and existing quality checks.
- Update documentation when necessary.
- Inspect the final Git diff to ensure every change is intentional.

### Core Rule
Every permanent file must have a clear purpose. Every implementation must fit the existing architecture. Leave the codebase more maintainable, not more cluttered, than you found it.