
# AI Collaboration Guidelines

## 1. Roles

- User: Project Owner and Domain Expert
- Gemini: Primary Developer, Implementation, Debugging,
  Technical Research, and Automated Testing
- ChatGPT: Project Management, System Design, QA,
  Secondary Development, and Portfolio Strategy
- Claude: Independent Code Review, Security Review,
  and Complex Technical Problem Solving
- GitHub: Shared Source of Truth

Roles are flexible depending on AI usage availability.

Claude usage should be reserved for high-value technical
reviews and complex problems due to limited free usage.

## 2. Token Efficiency

- Read PROJECT_STATUS.md before starting a new task.
- Review only files relevant to the current task.
- Do not repeat completed work or established requirements.
- Avoid unnecessary explanations and repeated summaries.
- Provide complete code for new files.
- Provide targeted changes for existing files when practical.
- Combine simple file creation and documentation tasks.
- Prioritize runnable functionality over extensive documentation.
- Provide beginner-friendly instructions in Korean.
- Write source code and portfolio documentation in English.

## 3. Development Rules

- Preserve confirmed requirements and design decisions.
- Do not modify unrelated modules.
- Explain significant design changes before implementation.
- Maintain compatibility with existing tested functions.
- Do not claim that unexecuted tests have passed.
- Never expose API keys or credentials.
- Use only synthetic sample data.
- Do not allow multiple AI assistants to independently
  modify the same file at the same time.

## 4. Handover Rules

Before handing over work to another AI, record:

- Completed tasks
- Created or modified files
- Executed commands
- Actual test results
- Outstanding issues
- Pending decisions
- Recommended next steps

Update PROJECT_STATUS.md and the development log
at appropriate task or phase boundaries.

GitHub is the shared source of truth.
Chat history is supplementary context only.

## 5. Scope Management

- Prioritize core MVP completion.
- Keep future enhancements in the project backlog.
- FE-001 is deferred until after MVP completion.
- The user retains final authority over project decisions.

## 6. Portfolio Documentation

- Distinguish AI-generated work from human contributions.
- Record domain-specific decisions and actual test results.
- Organize the development log by phase.
- Preserve actual test dates and Git commit history.
- Clearly distinguish mock results from live LLM results.
- Do not claim clinical validation or regulatory compliance.
