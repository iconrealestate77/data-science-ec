from agents.llm import chat, list_models, pick_model


def main():
    models = list_models()
    print("Models available:", len(models))
    for m in models:
        print("  ", m)
    model = pick_model(models)
    print("\nUsing model:", model)
    answer, hdr = chat(
        "Responde en una sola frase en español: ¿qué es una encuesta de intención de voto?",
        system="Eres un asistente claro y preciso.",
        model=model,
    )
    print("\nAnswer:", answer)
    print("\nRate-limit headers:")
    for k, v in hdr.items():
        if k.lower().startswith("x-ratelimit") or k.lower() == "retry-after":
            print("  ", k + ":", v)


if __name__ == "__main__":
    main()
