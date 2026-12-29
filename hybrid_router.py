import keyword_router
import llm_router


def prepare():
    llm_router.prepare()


def decide(text):
    person, reason = keyword_router.decide(text)
    if person:
        return person, f"kelime eşleşti, {reason}"
    person, reason = llm_router.decide(text)
    return person, f"LLM'e soruldu, {reason}"
