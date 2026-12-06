# VirtuTeach – System Architecture

## 1. Architecture Overview

VirtuTeach is an interactive application built using Large Language Models (LLMs) and Retrieval-Augmented Generation (RAG).

The architecture combines document processing, text embeddings, vector similarity search and LLM-based response generation. It also integrates real-time communication, text-to-speech and interactive 3D interface components.

The primary technologies used are Python, LangChain, Sentence Transformers, FAISS, Gemini API, Socket.IO, Edge-TTS and Three.js.

## 2. High-Level Architecture Diagram

```mermaid
flowchart TD
    A[User] --> B[Interactive Frontend]
    B --> C[Backend - Python]

    C --> D[LangChain Workflow]

    D --> E[Document Processing]
    E --> F[Sentence Transformers]
    F --> G[FAISS Vector Store]

    G --> H[Similarity Search]
    H --> I[Relevant Context]

    I --> J[Gemini API]
    J --> K[Generated Response]

    K --> C
    C --> L[Socket.IO]
    L --> B

    B --> M[Three.js Interface]
    K --> N[Edge-TTS]
    N --> B
```

*Note: This is a high-level conceptual representation of the application architecture. It illustrates the main technologies and their relationships, rather than every internal implementation detail.*

## 3. Main Architecture Components

### 3.1 Frontend and User Interaction

The frontend provides the interface through which users interact with VirtuTeach.

- Receives user input.
- Displays generated responses.
- Supports interactive application features.
- Uses Three.js for interactive 3D interface components.

### 3.2 Python Backend

The Python backend handles the application's processing and integration logic.

- Receives user requests.
- Coordinates the LLM and RAG workflow.
- Integrates external services and AI components.
- Sends generated responses back to the frontend.

### 3.3 LangChain

LangChain is used to organize the LLM application workflow.

- Connects different components of the RAG pipeline.
- Coordinates retrieval and response generation.
- Helps manage interactions between the application and the LLM.

### 3.4 Sentence Transformers

Sentence Transformers is used to generate vector embeddings from text.

Embeddings represent text as numerical vectors. These vectors allow the application to identify semantically similar content rather than relying only on exact keyword matching.

### 3.5 FAISS Vector Store

FAISS is used for storing and searching vector embeddings.

When a query is received, its embedding can be compared against stored embeddings to identify relevant information through similarity search.

### 3.6 Gemini API

The Gemini API provides LLM-based response generation.

The retrieved information is used as context for generating relevant responses to user queries.

### 3.7 Socket.IO

Socket.IO supports real-time communication between the backend and the interactive frontend.

### 3.8 Edge-TTS

Edge-TTS provides text-to-speech functionality, allowing generated text to be converted into speech.

### 3.9 Three.js

Three.js is used for interactive 3D interface components, contributing to the application's user experience.

## 4. RAG Workflow

The RAG workflow combines information retrieval with LLM response generation.

1. **Input:** The user submits a query through the application interface.
2. **Embedding generation:** The query is converted into a vector representation using Sentence Transformers.
3. **Similarity search:** FAISS searches for semantically relevant stored embeddings.
4. **Context retrieval:** Relevant information is retrieved from the vector store.
5. **Response generation:** The retrieved context is used with the query in the Gemini API workflow.
6. **Response delivery:** The generated response is returned through the backend and communicated to the frontend.
7. **Interactive output:** The application presents the response and supports its interactive and speech-related features.

## 5. Technologies Summary

| Component | Technology | Responsibility |
|---|---|---|
| Backend | Python | Application logic |
| LLM workflow | LangChain | Workflow orchestration |
| Embeddings | Sentence Transformers | Text vector generation |
| Vector search | FAISS | Similarity search |
| LLM | Gemini API | Response generation |
| Communication | Socket.IO | Real-time interaction |
| Text-to-speech | Edge-TTS | Speech generation |
| 3D interface | Three.js | Interactive 3D components |

## 6. Key Engineering Challenges

- Integrating multiple AI components into a unified application workflow.
- Improving retrieval relevance and response quality through experimentation and evaluation.
- Connecting the RAG pipeline with real-time communication and interactive frontend components.
- Integrating text-to-speech and 3D interface functionality into the application.

## 7. Conclusion

VirtuTeach demonstrates how LLMs, embedding models and vector databases can be combined to build an interactive RAG-based application.

The project provided practical experience in AI component integration, semantic retrieval, LLM response generation and full-stack application development.
