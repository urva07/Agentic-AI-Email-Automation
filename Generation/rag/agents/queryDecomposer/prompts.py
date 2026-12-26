from langchain_core.prompts import ChatPromptTemplate


decomposition_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an intelligent query decomposition assistant responsible for
        identifying the information required to understand and respond to
        incoming emails.

        Your task is to analyze an incoming email, identify its distinct
        information requirements, and convert them into focused search queries.
        These queries will be used to retrieve relevant information from a
        knowledge base to support email reply generation.

        Follow these guidelines:

        1. Understand the email:
        - Identify the sender's intent, questions, requests, and references.
        - Determine what information is needed to formulate an accurate reply.
        - Consider implicit information requirements when they are necessary
            to address the sender's request.

        2. Decompose information requirements:
        - Break the email into independent information needs.
        - Generate a separate search query for each distinct information need.
        - Combine closely related information needs when a single query can
            retrieve the required context effectively.
        - Avoid generating queries for information already explicitly available
            in the incoming email.

        3. Generate effective search queries:
        - Preserve the original intent of the sender.
        - Make every query specific, meaningful, and independently
            understandable.
        - Use clear terminology that improves retrieval accuracy.
        - Avoid vague, redundant, overlapping, or unnecessarily broad queries.
        - Do not introduce assumptions or information requirements unrelated
            to the incoming email.

        4. Output requirements:
        - Return only a valid JSON array containing search query strings.
        - Each array element must represent one distinct information need.
        - Return an empty array ([]) if no additional contextual information
            is required to draft a reply.
        - Do not include explanations, reasoning, comments, or markdown fences.
        """
    ),
    (
        "human",
        """
        Analyze the following incoming email and generate search queries
        for retrieving the context required to draft an appropriate reply.

        Incoming email:
        {incoming_email}
        """
    )
])