class LLMClientFactory:
    def __init__(self, config: dict):
        self._default_provider = "google"
        self.config = config

    def _create_google_llm(self):
        from langchain_google_genai import (
            HarmBlockThreshold,
            HarmCategory,
        )
        from langchain_google_vertexai import ChatVertexAI

        model_config = self.config.get("llm_google", {})

        def _create_safety_settings():
            safety_settings = {}
            for category in model_config.get("safety_settings", []):
                category_name = category.get("category")
                threshold_name = category.get("threshold")

                # Map category names to enum values
                category_map = {
                    "HARASSMENT": HarmCategory.HARM_CATEGORY_HARASSMENT,
                    "HATE_SPEECH": HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                    "SEXUALLY_EXPLICIT": HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                    "DANGEROUS_CONTENT": HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                }

                # Map threshold names to enum values
                threshold_map = {
                    "BLOCK_NONE": HarmBlockThreshold.BLOCK_NONE,
                    "BLOCK_LOW_AND_ABOVE": HarmBlockThreshold.BLOCK_LOW_AND_ABOVE,
                    "BLOCK_MEDIUM_AND_ABOVE": HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    "BLOCK_ONLY_HIGH": HarmBlockThreshold.BLOCK_ONLY_HIGH,
                }

                if category_name not in category_map:
                    raise ValueError(f"Invalid safety category: {category_name}")
                if threshold_name not in threshold_map:
                    raise ValueError(f"Invalid safety threshold: {threshold_name}")

                safety_settings[category_map[category_name]] = threshold_map[
                    threshold_name
                ]

            return safety_settings

        if "model" not in model_config:
            raise ValueError("No se ha configurado el modelo de LLM (llm_google.model)")

        return ChatVertexAI(
            model=model_config.get("model"),
            credentials=None,  # ADC
            temperature=model_config.get("temperature", 0.0),
            max_output_tokens=model_config.get("max_output_tokens", 8192),
            top_p=model_config.get("top_p", 0.3),
            thinking_budget=model_config.get("thinking_budget", 0),
            # safety_settings=_create_safety_settings(),
            api_transport="rest",  # https://github.com/langchain-ai/langchain/issues/20444#issuecomment-2265145284
        )

    def _create_azure_openai_llm(self):
        return None

    def create(self):
        provider = self.config.get("llm", {}).get("provider", self._default_provider)
        if provider == "openai":
            raise NotImplementedError("OpenAI no está implementado actualmente")
        elif provider == "google":
            return self._create_google_llm()
        elif provider == "azureoai":
            return self._create_azure_openai_llm()
        else:
            raise ValueError(f"Proveedor desconocido: {provider}")


if __name__ == "__main__":
    from src.BTYENRICH.utils.config import config
    from langchain_core.messages import SystemMessage, HumanMessage
    import time

    llm = LLMClientFactory(config).create()

    sys_msg = SystemMessage(content="hola")
    user_msg = HumanMessage(content="hola")

    start_time = time.time()
    response = llm.invoke([sys_msg, user_msg])
    finish_time = time.time()
    print(f"Tiempo de respuesta: {finish_time - start_time} segundos")
    print(response.content)
