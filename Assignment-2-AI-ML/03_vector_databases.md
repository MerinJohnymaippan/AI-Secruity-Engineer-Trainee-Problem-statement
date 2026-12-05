 Assignment 2 – Question 3: Vector Databases

 1. Introduction

A vector database is a database system designed to store, index and search numerical vector representations of data.

Traditional databases are generally designed to retrieve records using exact values, conditions or structured queries. Vector databases support similarity-based retrieval, allowing applications to find information that is semantically or mathematically similar to a query.

Vector databases are particularly useful in AI applications involving semantic search, recommendation systems, image retrieval and Retrieval-Augmented Generation (RAG).

 2. What Are Vector Embeddings?

A vector embedding is a numerical representation of data, such as text, images or audio.

An embedding model converts input data into a list of numerical values. These values represent meaningful characteristics of the input in a mathematical space.

For example, the following sentences have similar meanings:

- "How can I reset my password?"
- "What should I do if I forget my login credentials?"

Although the words are different, an embedding model may generate vectors that are close to each other because their semantic meanings are similar.

This makes it possible to retrieve relevant information even when the query does not use the exact words contained in a document.

 3. How Does a Vector Database Work?

A typical vector database workflow involves the following steps:

 3.1 Embedding Generation

An embedding model converts text or other input data into numerical vectors.

For a document-based application, documents are generally divided into smaller chunks before generating embeddings.

 3.2 Vector Storage

The generated vectors are stored along with associated metadata.

For example, a stored record may contain:

- Vector embedding.
- Original text or a reference to the text.
- Document name.
- Page number or section.
- Department or access classification.

 3.3 Indexing

Vector databases use indexing techniques to improve similarity-search performance.

For large datasets, approximate nearest-neighbor (ANN) indexing can reduce the amount of computation required compared with checking every vector.

 3.4 Similarity Search

When a user submits a query, the embedding model converts the query into a vector.

The database compares this vector with stored vectors and retrieves the nearest matches.

Common similarity measures include:

- Cosine similarity: Measures the cosine of the angle between two vectors.
- Euclidean distance: Measures the straight-line distance between two vectors.
- Dot product: Measures the product of corresponding vector dimensions.

The appropriate metric depends on the embedding model and how its vectors are designed.

 3.5 Metadata Filtering

Vector search can be combined with metadata filters.

For example, an internal company chatbot may retrieve documents only from the HR department or only from documents that the requesting user is authorized to access.

Metadata filtering is useful for narrowing search results and enforcing application-level access policies.

 4. Traditional Databases vs Vector Databases

| Feature | Traditional relational database | Vector database |
|---|---|---|
| Data representation | Structured rows and columns | Numerical vectors with associated metadata |
| Primary retrieval | Exact matching and structured queries | Similarity-based retrieval |
| Query approach | SQL conditions and joins | Vector similarity search |
| Typical use cases | Transactions, employee records and inventory | Semantic search, RAG and recommendations |
| Search behavior | Finds records matching specified conditions | Finds records with similar vector representations |

A traditional database is still useful for structured business information. A vector database is useful when an application needs to retrieve information based on semantic similarity.

They can also be used together in the same application.

 5. Popular Vector Database Solutions

 5.1 FAISS

FAISS (Facebook AI Similarity Search) is a library developed for efficient similarity search and clustering of dense vectors.

Features:

- Supports efficient nearest-neighbor search.
- Provides different indexing approaches.
- Can be used for large-scale vector similarity workloads.
- Integrates well with Python-based machine learning applications.

Advantages:

- Open-source.
- Flexible indexing options.
- Useful for research, experimentation and custom retrieval pipelines.
- Works well with embedding models and RAG applications.

Limitations:

- FAISS is primarily a similarity-search library rather than a complete database service.
- Persistence, metadata management, filtering and application-level access control need to be handled separately or through additional components.

 5.2 Chroma

Chroma is an open-source vector database designed for AI applications.

Features:

- Stores embeddings and associated documents or metadata.
- Provides similarity search.
- Integrates with common AI and RAG frameworks.
- Supports local development and deployment options.

Advantages:

- Simple to get started with.
- Useful for prototypes and smaller RAG applications.
- Python-friendly integration.

Limitations:

- Production deployment and scaling requirements should be evaluated for the intended workload.
- Operational and security requirements need to be considered when deploying it for multiple users.

 5.3 Qdrant

Qdrant is a vector database designed for similarity search and vector retrieval.

Features:

- Stores vectors and payload metadata.
- Supports similarity search.
- Provides metadata filtering.
- Supports approximate nearest-neighbor indexing.
- Offers deployment options for different workloads.

Advantages:

- Useful for RAG and semantic-search applications.
- Supports metadata filtering.
- Can be deployed as a self-hosted service.
- Provides capabilities useful for building multi-user retrieval systems.

Limitations:

- Requires deployment, configuration and operational monitoring when self-hosted.
- Resource requirements and indexing behavior should be evaluated against the expected data size and query load.

 5.4 Pinecone

Pinecone is a managed vector database service.

Features:

- Managed vector storage and search.
- Similarity-based retrieval.
- Metadata filtering.
- Infrastructure management handled by the service.

Advantages:

- Reduces the amount of infrastructure that an application team needs to operate.
- Useful when managed infrastructure is preferred.
- Provides a service-oriented approach to vector search.

Limitations:

- Depends on an external service and its availability.
- Pricing and data residency requirements must be considered.
- Vendor dependency should be evaluated.

 5.5 pgvector

pgvector is an extension for PostgreSQL that adds vector storage and similarity-search capabilities.

Features:

- Stores vector embeddings in PostgreSQL.
- Supports vector similarity operations.
- Can be used alongside relational data.
- Supports indexing approaches for vector search.

Advantages:

- Useful when an application already uses PostgreSQL.
- Keeps relational and vector data within one database system.
- Can reduce the need to operate a separate vector database for suitable workloads.

Limitations:

- Performance depends on database configuration, indexing and workload.
- Very large or specialized vector workloads may require a dedicated vector-search system.

 6. Comparison of Vector Database Solutions

| Solution | Type | Key strength | Suitable use case |
|---|---|---|---|
| FAISS | Similarity-search library | Flexible and efficient vector search | Custom retrieval pipelines and experiments |
| Chroma | Vector database | Simple development experience | Prototypes and smaller RAG applications |
| Qdrant | Vector database | Vector search with metadata filtering | RAG and multi-user retrieval systems |
| Pinecone | Managed vector database | Managed infrastructure | Applications preferring a managed service |
| pgvector | PostgreSQL extension | Combines relational and vector data | Applications already using PostgreSQL |

 7. Hypothetical Use Case: Internal Company Knowledge Chatbot

Consider an organization that wants to build an internal chatbot to help employees find information from company documents.

The organization has documents such as:

- HR policies.
- Technical documentation.
- Internal procedures.
- Product manuals.
- Frequently asked questions.
- Department-specific guidelines.

Employees should be able to ask natural-language questions and receive answers based on relevant internal documents.

 Requirements

The solution should:

1. Store embeddings generated from company documents.
2. Retrieve relevant document chunks based on user queries.
3. Support metadata filtering.
4. Allow the application to enforce document-level access permissions.
5. Support growth in document volume and user activity.
6. Provide reliable retrieval performance.
7. Support secure deployment and operational monitoring.

 8. Recommended Database: Qdrant

For this hypothetical use case, I would select Qdrant.

The main reason is its combination of vector similarity search and metadata filtering, which is useful for a document-based RAG application.

 Reasons for Selection

1. Similarity Search*

Qdrant can retrieve document chunks based on the semantic similarity between the user's question and stored document embeddings.

2. Metadata Filtering

Document metadata can be used to narrow search results. For example, the application can filter by department, document category or access classification.

3. RAG Integration

Qdrant can be integrated into a Python-based RAG pipeline with embedding models and LLM frameworks.

4. Deployment Flexibility

It provides self-hosted deployment options, which can be useful when an organization needs greater control over its infrastructure and data.

5. Separation of Responsibilities

The application can keep user authentication and authorization in the backend while using Qdrant for vector storage and retrieval.

 Important Security Consideration

Metadata filtering alone should not be treated as a complete authorization system.

The backend must authenticate the user, determine their document permissions and apply trusted filters during retrieval. It should also prevent users from changing filters to access restricted documents.

 9. Limitations and Trade-offs

Qdrant is not automatically the best solution for every application.

Some considerations include:

- It requires deployment and operational management when self-hosted.
- Index configuration and resource allocation affect performance.
- The quality of search results depends on the embedding model and document chunking strategy.
- Access control must be implemented correctly by the surrounding application.
- Database performance should be tested with realistic document volumes and concurrent queries.

For a small prototype, FAISS or Chroma may be sufficient. For an application that already relies heavily on PostgreSQL, pgvector may also be a reasonable choice.

The final selection should depend on data volume, latency requirements, security needs, infrastructure and operational cost.

 10. Conclusion

Vector databases are an important component of modern AI applications because they enable semantic search and similarity-based retrieval.

They are particularly useful in RAG systems, where relevant information must be retrieved from an external knowledge source before an LLM generates a response.

For the hypothetical internal company knowledge chatbot, I would choose Qdrant because its vector-search and metadata-filtering capabilities fit the retrieval requirements. However, secure document authorization must still be enforced by the application backend.