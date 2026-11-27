import time
from crewai import Agent, Task, Crew, Process, LLM
from config import settings

# Models tried in order if the primary is overloaded (503) or missing (404)
# Names must match exactly what the API returns (strip "models/" prefix for crewai/LiteLLM)
_FALLBACK_MODELS = [
    settings.gemini_model,          # from .env  (e.g. gemini-3.8-flash)
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
]

def _llm(model: str = None):
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env and restart.")
    m = model or settings.gemini_model
    return LLM(
        model=f"gemini/{m}",
        api_key=settings.gemini_api_key,
        temperature=0.2,
        max_tokens=1800,
    )


def _is_retryable(exc: Exception) -> bool:
    """Return True for transient 503 / rate-limit errors worth retrying."""
    msg = str(exc).lower()
    return any(k in msg for k in ("503", "unavailable", "429", "rate", "quota", "overload"))


def _is_model_gone(exc: Exception) -> bool:
    """Return True when the model itself is 404-not-found."""
    msg = str(exc).lower()
    return "404" in msg or "not_found" in msg or "no longer available" in msg


def run_crew_reviews(proposal: str, evidence: str) -> dict:
    """
    Run CrewAI analyst + budget reviews with:
      - Exponential-backoff retry (up to 4 attempts, waits 5s→15s→30s)
      - Automatic fallback to the next model on 404 / persistent 503
    """
    tried_models = []
    models_queue = list(dict.fromkeys(_FALLBACK_MODELS))   # deduplicate, keep order

    for model in models_queue:
        if model in tried_models:
            continue
        tried_models.append(model)

        last_exc = None
        for attempt in range(1, 5):          # up to 4 attempts per model
            try:
                llm = _llm(model)

                analyst = Agent(
                    role="Proposal Analyst",
                    goal="Evaluate problem clarity, relevance, innovation, learning value and deliverables against the supplied rubric.",
                    backstory="You are a careful academic proposal analyst. You distinguish evidence from assumptions and never invent policy.",
                    llm=llm, verbose=False, allow_delegation=False,
                )
                budget = Agent(
                    role="Budget Reviewer",
                    goal="Check team size, project duration, itemized costs, budget cap and resource availability.",
                    backstory="You are a strict resource and budget reviewer who flags every missing or over-limit item.",
                    llm=llm, verbose=False, allow_delegation=False,
                )
                t1 = Task(
                    description=(
                        f"Review the proposal using ONLY the supplied evidence. "
                        f"Give 0-5 scores for problem clarity/relevance, innovation/learning value, "
                        f"and deliverables/measurable outcomes. Explain strengths, weaknesses, missing "
                        f"evidence, and cite source filename + section for every policy/rubric claim. "
                        f"If evidence is absent, say so. Do not make the final approval decision.\n"
                        f"PROPOSAL:\n{proposal}\nRETRIEVED EVIDENCE:\n{evidence}"
                    ),
                    expected_output="Structured Proposal Analyst report with three numeric scores, strengths, gaps and source/section citations.",
                    agent=analyst,
                )
                t2 = Task(
                    description=(
                        f"Review feasibility and resources using ONLY the evidence. Check team size, "
                        f"duration, INR budget cap, itemized costs, open-source preference, contingency "
                        f"for paid services, testing and technical feasibility. Identify explicit "
                        f"violations separately from missing information. Cite source filename + section. "
                        f"Do not make final approval decision.\n"
                        f"PROPOSAL:\n{proposal}\nRETRIEVED EVIDENCE:\n{evidence}"
                    ),
                    expected_output="Structured Budget Reviewer report with constraint checks, missing information, costs and citations.",
                    agent=budget,
                )

                crew = Crew(agents=[analyst, budget], tasks=[t1, t2], process=Process.sequential, verbose=False)
                result = crew.kickoff()

                return {
                    "analyst": str(result.tasks_output[0]) if result.tasks_output else str(result),
                    "budget":  str(result.tasks_output[1]) if len(result.tasks_output) > 1 else "Budget review output unavailable.",
                }

            except Exception as exc:
                last_exc = exc

                if _is_model_gone(exc):
                    # This model is gone — skip to next immediately
                    print(f"[agents] Model '{model}' not found — trying next fallback.")
                    break

                if _is_retryable(exc):
                    wait = 5 * attempt          # 5 s, 10 s, 15 s, 20 s
                    print(f"[agents] 503/overload on '{model}' (attempt {attempt}/4) — retrying in {wait}s…")
                    time.sleep(wait)
                    if attempt == 4:
                        # Exhausted retries for this model → try the next one
                        print(f"[agents] Giving up on '{model}' after 4 attempts — switching model.")
                    continue

                # Any other error (auth, etc.) — raise immediately
                raise

    # All models exhausted
    raise RuntimeError(
        f"All Gemini models are currently unavailable after trying: {tried_models}. "
        f"Last error: {last_exc}"
    )
