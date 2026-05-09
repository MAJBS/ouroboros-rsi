Ouroboros: A Prototype for Recursive Self-Improvement (RSI)

    "I now believe that recursive self-improvement has a 60% chance of happening by the end of 2028... AI systems might soon be capable of building themselves." — Jack Clark (Import AI)

Ouroboros is an advanced, experimental AI agent framework designed to demonstrate Recursive Self-Improvement (RSI). It does not merely generate code to solve external problems; it possesses episodic memory, employs genetic algorithms for code evolution, and crucially, it can autonomously patch its own core architectural source code if it detects stagnation.
Core Capabilities

    Algorithmic Evolution (Domain Level): Solves complex computer science problems (Sorting, Knapsack, Pathfinding, Symbolic Regression) by generating, benchmarking, and evolving Python code. It maintains a "Hall of Fame" and uses LLM-guided Genetic Algorithms (Crossover and Mutation) to breed highly optimized solutions.

    Architectural Self-Modification (Meta Level): If the MetaGuia (Meta-Guide) detects chronic stagnation or regression failures, it triggers the Architect Protocol. The LLM analyzes the system's core files (orquestador.py, maestro.py, etc.), generates a SEARCH/REPLACE patch, runs a 3-stage dry-run certification (Syntax, Integrity, Endurance), and commits the changes to its own source code.

    Semantic Episodic Memory (RAG): Uses SentenceTransformers and FAISS to maintain a Knowledge Mesh (MallaDeConocimiento). It records every attempt as an "Episode" and uses K-Means clustering on failures to abstract "Meta-Strategies" (Concepts), which are retrieved via vector search to guide future prompts.

    The Genesis Protocol: Autonomous domain creation. You can prompt the system with a new problem (e.g., "Create a domain for text compression"). The LLM will write the evaluator, the test data generator, the base algorithm, and the curriculum JSON, validate the module dynamically, and start optimizing it.

System Architecture

Ouroboros is built on a highly modular, decoupled architecture:
1. The Core (nucleo/)

    Orquestador (Orchestrator): The infinite loop. Manages patience, triggers consolidation, and handles the Crisis Protocol.

    Maestro (Master): The evaluator and memory manager. It tests candidate code against the Domain Cartridge, manages the Hall of Fame, records episodes, and abstracts meta-strategies.

    MetaGuia (Meta-Guide): The progress monitor. Tracks performance metrics across cycles. If metrics plateau, it raises a Meta-Failure.

    AplicadorDeParches (Patch Applicator): The RSI engine. Safely applies LLM-generated patches to the framework's own codebase using transactional backups and AST syntax validation.

    GeneradorCodigoLLM (LLM Generator): The interface with Gemini 2.5 Flash. Handles standard generation, crossover, mutation, and forensic black-box logging.

2. The Memory Engine (nucleo/memoria/)

    GeometraSemantico: Generates 384-dimensional embeddings using all-MiniLM-L6-v2.

    MallaDeConocimiento: A dual FAISS-index RAG system storing NodoEpisodio (raw attempts) and NodoEstrategia (abstracted rules). It includes resonance detection to reinforce successful strategies and pruning for ineffective ones.

3. Domain Cartridges (dominios/)

Plugins that adhere to the DominioCartucho abstract base class. They provide the sandbox environment, test data generation, and strict evaluation metrics (e.g., execution time via time.perf_counter, AST complexity penalties).

    Included Domains: Sorting (vs. Optimized QuickSort), 0/1 Knapsack (DP), 2D Grid Pathfinding, Text Compression (RLE), Symbolic Regression.

4. Data Factory (data_factory/)

Automatically records successful interactions (Context, Prompt, Reasoning, Code) into JSONL format, preparing datasets for future offline Fine-Tuning of smaller models (e.g., Qwen/Llama).
Installation & Setup

Prerequisites: Python 3.10+, Git.

    Clone the repository:
    git clone https://github.com/yourusername/ouroboros-rsi.git
    cd ouroboros-rsi

    Install dependencies:
    pip install -r requirements.txt
    (Note: This includes torch, sentence-transformers, faiss-cpu, and google-generativeai)

    Configure Environment:
    Copy the example environment file and add your Gemini API keys (comma-separated for automatic rotation on quota limits).
    cp .env.example .env
    (Edit .env and add your GOOGLE_API_KEYS)

Usage
Standard Mode (Optimize an existing domain)

Run the orchestrator targeting a specific domain cartridge:
python -m nucleo.orquestador sorting

Watch the console as Ouroboros generates code, benchmarks it, saves champions to the Hall of Fame, and updates its FAISS memory.
Genesis Mode (Create a new domain autonomously)

Ask the system to build a completely new evaluation environment:
python -m nucleo.lanzador "Create a domain to solve the Traveling Salesperson Problem using graphs"

The system will generate the Python files, validate the module, and immediately start the RSI loop on the newly created problem.
Brain Scanner (Visualization)

Inspect the concepts the AI has abstracted into its long-term memory:
python herramientas/escaner.py
Disclaimer & Safety Warning

This software modifies its own source code.
The AplicadorDeParches module has permissions to rewrite files in the nucleo/ directory. While it includes a 3-stage dry-run certification and backup restoration, it is highly recommended to run Ouroboros inside a Docker container or a dedicated Virtual Machine. Do not run this in a production environment with sensitive data.
Roadmap

    English translation of internal logging and variables.

    Integration with local models (Ollama/vLLM) to reduce API dependency.

    Multi-agent debate for the Architect module before applying patches.

    Sandboxed execution via Docker for the Domain Evaluators.

Contributing

Contributions, issues, and feature requests are welcome!

Built as a Proof of Concept for the automated future of AI R&D.