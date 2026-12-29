# Ruiki — Research lead pool (276 candidates)

> **2026-12-06 research reset:** Priority labels and prior source-verification counts below are historical, not a current selection decision. See [Research reset v2](research-reset-v2.md) for problem-first evidence and experiment ordering. No entries are approved dependencies. Original IDs are preserved for provenance.

2026-12-06 · Phase 0 · Không phải dependency manifest. P0 = nghiên cứu trước, P1/P2 = sàng lọc sau. Nguồn ảnh là nhận diện hoặc đối chiếu tên, không bảo đảm chính xác owner. Đã thấy nguồn web = trang repo hoặc kết quả tìm kiếm đã truy xuất; chưa phải audit code, license, pin commit hay benchmark. Những mục còn lại là ứng viên cần xác minh URL, trạng thái bảo trì, license, chi phí và compatibility. Không cài tự động. Thay thế ứng viên sai/không phù hợp sau khi audit; không chạy theo số sao.

## 01 — Skill standards & engineering workflows

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R001 | [agentskills/agentskills](https://github.com/agentskills/agentskills) | Chuẩn đóng gói skill | P0 | Mở rộng | Đã thấy nguồn web |
| R002 | [anthropics/skills](https://github.com/anthropics/skills) | Ví dụ cấu trúc skill | P1/P2 | Mở rộng | Chờ xác minh |
| R003 | [obra/superpowers](https://github.com/obra/superpowers) | Quy trình kiểm thử và review | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R004 | [github/spec-kit](https://github.com/github/spec-kit) | Đặc tả trước triển khai | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R005 | [mattpocock/skills](https://github.com/mattpocock/skills) | Quy trình kỹ thuật tinh gọn | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R006 | [affaan-m/everything-claude-code](https://github.com/affaan-m/everything-claude-code) | Hooks và quy tắc agent | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R007 | [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) | Vai trò chuyên môn; compact conversational behavior rules | P1/P2 (historical); STUDY | Ảnh/đối chiếu tên; pinned source review | E2-partial, MIT; [audit](r29-msitarzewski-review.md), no adoption |
| R008 | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | Quy tắc thẩm mỹ giao diện | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R009 | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | Kỹ năng web | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R010 | [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | Kỹ năng SEO | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R011 | [cobusgreyling/loop-engineering](https://github.com/cobusgreyling/loop-engineering) | Thiết kế vòng lặp | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R012 | [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) | Phân công studio game | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R013 | [Orchestra-Research/AI-Research-SKILLs](https://github.com/Orchestra-Research/AI-Research-SKILLs) | Quy trình nghiên cứu | P1/P2 | Mở rộng | Đã thấy nguồn web |
| R014 | [wshobson/agents](https://github.com/wshobson/agents) | Tổ chức skill và agent | P1/P2 | Mở rộng | Chờ xác minh |
| R015 | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | Workflow kỹ thuật | P1/P2 | Mở rộng | Chờ xác minh |
| R016 | [modelcontextprotocol/modelcontextprotocol](https://github.com/modelcontextprotocol/modelcontextprotocol) | Chuẩn giao tiếp công cụ | P0 | Mở rộng | Đã thấy nguồn web |
| R017 | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) | Adapter MCP | P1/P2 | Mở rộng | Chờ xác minh |
| R018 | [modelcontextprotocol/typescript-sdk](https://github.com/modelcontextprotocol/typescript-sdk) | Adapter MCP JS | P1/P2 | Mở rộng | Chờ xác minh |
| R019 | [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) | Mẫu server công cụ | P1/P2 | Mở rộng | Chờ xác minh |
| R020 | [pydantic/pydantic](https://github.com/pydantic/pydantic) | Hợp đồng dữ liệu có kiểu | P0 | Mở rộng | Đã thấy nguồn web |

## 02 — Agent execution & orchestration

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R021 | [cline/cline](https://github.com/cline/cline) | Agent IDE | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R022 | [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | Agent kỹ thuật và sandbox | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R023 | [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) | Vòng lặp sửa mã | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R024 | [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | Harness tối giản | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R025 | [SWE-agent/SWE-ReX](https://github.com/SWE-agent/SWE-ReX) | Thực thi cách ly | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R026 | [Aider-AI/aider](https://github.com/Aider-AI/aider) | Chỉnh sửa mã qua Git | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R027 | [RooCodeInc/Roo-Code](https://github.com/RooCodeInc/Roo-Code) | Vai trò coding agent | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R028 | [continuedev/continue](https://github.com/continuedev/continue) | Tích hợp IDE | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R029 | [anomalyco/opencode](https://github.com/anomalyco/opencode) | Coding agent CLI | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R030 | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | Phân công đa agent | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R031 | [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | State machine và checkpoint | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R032 | [microsoft/autogen](https://github.com/microsoft/autogen) | Giao tiếp đa agent | P1/P2 | Mở rộng | Chờ xác minh |
| R033 | [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) | Agent có hợp đồng kiểu | P1/P2 | Mở rộng | Chờ xác minh |
| R034 | [huggingface/smolagents](https://github.com/huggingface/smolagents) | Agent nhẹ | P1/P2 | Mở rộng | Chờ xác minh |
| R035 | [HKUDS/nanobot](https://github.com/HKUDS/nanobot) | Kiến trúc trợ lý gọn | P0 | Mở rộng | Đã thấy nguồn web |
| R036 | [openclaw/openclaw](https://github.com/openclaw/openclaw) | Trợ lý và kênh giao tiếp | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R037 | [agno-agi/agno](https://github.com/agno-agi/agno) | Agent và memory | P1/P2 | Mở rộng | Chờ xác minh |
| R038 | [BerriAI/litellm](https://github.com/BerriAI/litellm) | Gateway nhiều model | P1/P2 | Mở rộng | Chờ xác minh |
| R039 | [PrefectHQ/prefect](https://github.com/PrefectHQ/prefect) | Điều phối tác vụ | P1/P2 | Mở rộng | Chờ xác minh |
| R040 | [temporalio/sdk-python](https://github.com/temporalio/sdk-python) | Workflow bền vững | P1/P2 | Mở rộng | Chờ xác minh |

## 03 — Local inference & resource efficiency

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R041 | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | Inference GGUF CPU/GPU | P0 | Mở rộng | Đã thấy nguồn web |
| R042 | [ggml-org/ggml](https://github.com/ggml-org/ggml) | Tensor runtime | P1/P2 | Mở rộng | Chờ xác minh |
| R043 | [ollama/ollama](https://github.com/ollama/ollama) | Quản lý model local | P1/P2 | Mở rộng | Chờ xác minh |
| R044 | [vllm-project/vllm](https://github.com/vllm-project/vllm) | Tham khảo scheduling inference | P1/P2 | Mở rộng | Chờ xác minh |
| R045 | [sgl-project/sglang](https://github.com/sgl-project/sglang) | Scheduling và constrained output | P1/P2 | Mở rộng | Chờ xác minh |
| R046 | [huggingface/transformers](https://github.com/huggingface/transformers) | Kiến trúc model | P1/P2 | Mở rộng | Chờ xác minh |
| R047 | [huggingface/tokenizers](https://github.com/huggingface/tokenizers) | Tokenization | P1/P2 | Mở rộng | Chờ xác minh |
| R048 | [huggingface/optimum](https://github.com/huggingface/optimum) | Tối ưu inference | P1/P2 | Mở rộng | Chờ xác minh |
| R049 | [huggingface/peft](https://github.com/huggingface/peft) | Adapter huấn luyện | P1/P2 | Mở rộng | Chờ xác minh |
| R050 | [TimDettmers/bitsandbytes](https://github.com/TimDettmers/bitsandbytes) | Lượng tử hóa trọng số | P1/P2 | Mở rộng | Chờ xác minh |
| R051 | [AutoGPTQ/AutoGPTQ](https://github.com/AutoGPTQ/AutoGPTQ) | Tham khảo lượng tử hóa | P1/P2 | Mở rộng | Chờ xác minh |
| R052 | [mlc-ai/mlc-llm](https://github.com/mlc-ai/mlc-llm) | Inference đa nền tảng | P1/P2 | Mở rộng | Chờ xác minh |
| R053 | [microsoft/onnxruntime](https://github.com/microsoft/onnxruntime) | Inference tối ưu | P1/P2 | Mở rộng | Chờ xác minh |
| R054 | [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) | STT local | P1/P2 | Mở rộng | Đã thấy nguồn web |
| R055 | [AlexsJones/llmfit](https://github.com/AlexsJones/llmfit) | Ước tính model phù hợp | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R056 | [QwenLM/Qwen3](https://github.com/QwenLM/Qwen3) | Tham khảo model Qwen | P1/P2 | Mở rộng | Chờ xác minh |
| R057 | [deepseek-ai/DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) | Suy luận và distillation | P1/P2 | Mở rộng | Chờ xác minh |
| R058 | [astral-sh/uv](https://github.com/astral-sh/uv) | Quản lý môi trường Python | P1/P2 | Mở rộng | Chờ xác minh |
| R059 | [microsoft/LLMLingua](https://github.com/microsoft/LLMLingua) | Nén context | P0 | Mở rộng | Đã thấy nguồn web |
| R060 | [guidance-ai/guidance](https://github.com/guidance-ai/guidance) | Sinh đầu ra có ràng buộc | P1/P2 | Mở rộng | Chờ xác minh |

## 04 — Retrieval & knowledge graph

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R061 | [asg017/sqlite-vec](https://github.com/asg017/sqlite-vec) | Vector search nhúng | P0 | Mở rộng | Đã thấy nguồn web |
| R062 | [facebookresearch/faiss](https://github.com/facebookresearch/faiss) | ANN và vector quantization | P1/P2 | Mở rộng | Chờ xác minh |
| R063 | [unum-cloud/usearch](https://github.com/unum-cloud/usearch) | ANN nhẹ | P0 | Mở rộng | Đã thấy nguồn web |
| R064 | [nmslib/hnswlib](https://github.com/nmslib/hnswlib) | HNSW | P1/P2 | Mở rộng | Chờ xác minh |
| R065 | [qdrant/qdrant](https://github.com/qdrant/qdrant) | Vector search đối chứng | P1/P2 | Mở rộng | Chờ xác minh |
| R066 | [chroma-core/chroma](https://github.com/chroma-core/chroma) | Vector store đối chứng | P1/P2 | Mở rộng | Chờ xác minh |
| R067 | [tantivy-search/tantivy](https://github.com/tantivy-search/tantivy) | Full-text search | P1/P2 | Mở rộng | Chờ xác minh |
| R068 | [dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25) | BM25 baseline | P1/P2 | Mở rộng | Chờ xác minh |
| R069 | [huggingface/sentence-transformers](https://github.com/huggingface/sentence-transformers) | Embedding và rerank | P0 | Mở rộng | Đã thấy nguồn web |
| R070 | [FlagOpen/FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding) | Embedding và reranker | P1/P2 | Mở rộng | Chờ xác minh |
| R071 | [qdrant/fastembed](https://github.com/qdrant/fastembed) | Embedding local | P1/P2 | Mở rộng | Chờ xác minh |
| R072 | [microsoft/graphrag](https://github.com/microsoft/graphrag) | Truy xuất đồ thị | P0 | Mở rộng | Đã thấy nguồn web |
| R073 | [HKUDS/LightRAG](https://github.com/HKUDS/LightRAG) | Graph retrieval nhẹ | P1/P2 | Mở rộng | Chờ xác minh |
| R074 | [HKUDS/MiniRAG](https://github.com/HKUDS/MiniRAG) | RAG cho model nhỏ | P1/P2 | Mở rộng | Chờ xác minh |
| R075 | [parthsarthi03/raptor](https://github.com/parthsarthi03/raptor) | Truy xuất phân cấp | P1/P2 | Mở rộng | Chờ xác minh |
| R076 | [run-llama/llama_index](https://github.com/run-llama/llama_index) | Ingestion và indexing | P1/P2 | Mở rộng | Chờ xác minh |
| R077 | [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | Pipeline retrieval | P1/P2 | Mở rộng | Chờ xác minh |
| R078 | [networkx/networkx](https://github.com/networkx/networkx) | Đồ thị in-process | P0 | Mở rộng | Đã thấy nguồn web |
| R079 | [RDFLib/rdflib](https://github.com/RDFLib/rdflib) | Biểu diễn quan hệ RDF | P1/P2 | Mở rộng | Chờ xác minh |
| R080 | [oxigraph/oxigraph](https://github.com/oxigraph/oxigraph) | RDF store | P1/P2 | Mở rộng | Chờ xác minh |

## 05 — Memory, archive & ingestion

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R081 | [garrytan/gbrain](https://github.com/garrytan/gbrain) | Trí nhớ chung theo nguồn | P1/P2 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R082 | [crow-hq/llm-wiki-v2](https://github.com/crow-hq/llm-wiki-v2) | Wiki phân cấp | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R083 | [lum1104/Understand-Anything](https://github.com/lum1104/Understand-Anything) | Bản đồ mã nguồn | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R084 | [mem0ai/mem0](https://github.com/mem0ai/mem0) | Trí nhớ agent | P1/P2 | Mở rộng | Chờ xác minh |
| R085 | [letta-ai/letta](https://github.com/letta-ai/letta) | Quản lý context và memory | P1/P2 | Mở rộng | Chờ xác minh |
| R086 | [getzep/graphiti](https://github.com/getzep/graphiti) | Đồ thị tri thức theo thời gian | P1/P2 | Mở rộng | Chờ xác minh |
| R087 | [modelscope/agentscope](https://github.com/modelscope/agentscope) | Memory và agent runtime | P1/P2 | Mở rộng | Chờ xác minh |
| R088 | [openzim/libzim](https://github.com/openzim/libzim) | Đọc và ghi ZIM | P0 | Mở rộng | Đã thấy nguồn web |
| R089 | [openzim/zim-tools](https://github.com/openzim/zim-tools) | Công cụ xử lý ZIM | P1/P2 | Mở rộng | Chờ xác minh |
| R090 | [kiwix/kiwix-tools](https://github.com/kiwix/kiwix-tools) | Truy cập nội dung offline | P1/P2 | Mở rộng | Chờ xác minh |
| R091 | [openzim/python-libzim](https://github.com/openzim/python-libzim) | Binding Python | P1/P2 | Mở rộng | Đã thấy nguồn web |
| R092 | [meta/zstd](https://github.com/meta/zstd) | Nén dữ liệu | P0 | Mở rộng | Đã thấy nguồn web |
| R093 | [sqlite/sqlite](https://github.com/sqlite/sqlite) | Lưu trữ nhúng và FTS | P0 | Mở rộng | Đã thấy nguồn web |
| R094 | [duckdb/duckdb](https://github.com/duckdb/duckdb) | Phân tích dữ liệu local | P1/P2 | Mở rộng | Chờ xác minh |
| R095 | [jgm/pandoc](https://github.com/jgm/pandoc) | Chuyển đổi tài liệu | P1/P2 | Mở rộng | Chờ xác minh |
| R096 | [docling-project/docling](https://github.com/docling-project/docling) | Trích xuất cấu trúc tài liệu | P1/P2 | Mở rộng | Chờ xác minh |
| R097 | [Unstructured-IO/unstructured](https://github.com/Unstructured-IO/unstructured) | Ingestion tài liệu | P1/P2 | Mở rộng | Chờ xác minh |
| R098 | [mozilla/readability](https://github.com/mozilla/readability) | Trích văn bản web | P1/P2 | Mở rộng | Chờ xác minh |
| R099 | [tree-sitter/tree-sitter](https://github.com/tree-sitter/tree-sitter) | AST mã nguồn | P0 | Mở rộng | Đã thấy nguồn web |
| R100 | [datalab-to/marker](https://github.com/datalab-to/marker) | Chuyển PDF thành dữ liệu có cấu trúc | P1/P2 | Mở rộng | Chờ xác minh |

## 06 — Learning, synthesis & evaluation

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R101 | [MineDojo/Voyager](https://github.com/MineDojo/Voyager) | Thư viện skill tự sinh | P0 | Mở rộng | Đã thấy nguồn web |
| R102 | [ellisk42/ec](https://github.com/ellisk42/ec) | DreamCoder; trừu tượng hóa chương trình | P0 | Mở rộng | Đã thấy nguồn web |
| R103 | [google-deepmind/alphageometry](https://github.com/google-deepmind/alphageometry) | Kết hợp neural và symbolic | P1/P2 | Mở rộng | Chờ xác minh |
| R104 | [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy) | Tối ưu chương trình LLM | P1/P2 | Mở rộng | Chờ xác minh |
| R105 | [microsoft/semantic-kernel](https://github.com/microsoft/semantic-kernel) | Tổ hợp chức năng | P1/P2 | Mở rộng | Chờ xác minh |
| R106 | [openai/evals](https://github.com/openai/evals) | Mẫu đánh giá LLM | P1/P2 | Mở rộng | Chờ xác minh |
| R107 | [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | Benchmark model | P1/P2 | Mở rộng | Chờ xác minh |
| R108 | [SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench) | Benchmark sửa mã | P1/P2 | Mở rộng | Chờ xác minh |
| R109 | [harbor-framework/terminal-bench](https://github.com/harbor-framework/terminal-bench) | Benchmark terminal | P1/P2 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R110 | [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | Benchmark tương tác công cụ | P1/P2 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R111 | [confident-ai/deepeval](https://github.com/confident-ai/deepeval) | Đánh giá agent và LLM | P1/P2 | Mở rộng | Chờ xác minh |
| R112 | [explodinggradients/ragas](https://github.com/explodinggradients/ragas) | Đánh giá RAG | P1/P2 | Mở rộng | Chờ xác minh |
| R113 | [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | Regression prompt | P1/P2 | Mở rộng | Chờ xác minh |
| R114 | [THUDM/AgentBench](https://github.com/THUDM/AgentBench) | Benchmark năng lực agent | P1/P2 | Mở rộng | Đã thấy nguồn web |
| R115 | [hypothesisWorks/hypothesis](https://github.com/hypothesisWorks/hypothesis) | Property-based testing | P0 | Mở rộng | Đã thấy nguồn web |
| R116 | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | Kiểm thử tự động | P0 | Mở rộng | Đã thấy nguồn web |
| R117 | [google-deepmind/open_spiel](https://github.com/google-deepmind/open_spiel) | Môi trường đánh giá chiến lược | P1/P2 | Mở rộng | Chờ xác minh |
| R118 | [aimacode/aima-python](https://github.com/aimacode/aima-python) | Thuật toán AI cổ điển | P1/P2 | Mở rộng | Đã thấy nguồn web |
| R119 | [sympy/sympy](https://github.com/sympy/sympy) | Suy luận toán biểu tượng | P1/P2 | Mở rộng | Chờ xác minh |
| R120 | [Z3Prover/z3](https://github.com/Z3Prover/z3) | Kiểm tra ràng buộc | P1/P2 | Mở rộng | Chờ xác minh |

## 07 — Computer use, software & observability

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R121 | [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop) | Accessibility tree desktop | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R122 | [CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP) | Điều khiển Windows | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R123 | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | Browser MCP | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R124 | [microsoft/playwright](https://github.com/microsoft/playwright) | Kiểm thử browser | P0 | Mở rộng | Đã thấy nguồn web |
| R125 | [browser-use/browser-use](https://github.com/browser-use/browser-use) | Agent browser | P1/P2 | Mở rộng | Chờ xác minh |
| R126 | [pywinauto/pywinauto](https://github.com/pywinauto/pywinauto) | Windows UI Automation | P1/P2 | Mở rộng | Chờ xác minh |
| R127 | [asweigart/pyautogui](https://github.com/asweigart/pyautogui) | Điều khiển tọa độ dự phòng | P1/P2 | Mở rộng | Chờ xác minh |
| R128 | [InukaAsith/TwinDesk](https://github.com/InukaAsith/TwinDesk) | Kết nối đa thiết bị | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R129 | [Osmantic/ODS](https://github.com/Osmantic/ODS) | Tham khảo AI server cá nhân | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R130 | [git/git](https://github.com/git/git) | Version control | P1/P2 | Mở rộng | Chờ xác minh |
| R131 | [GitPython-developers/GitPython](https://github.com/GitPython-developers/GitPython) | Adapter Git | P1/P2 | Mở rộng | Chờ xác minh |
| R132 | [astral-sh/ruff](https://github.com/astral-sh/ruff) | Lint và format | P1/P2 | Mở rộng | Chờ xác minh |
| R133 | [python/mypy](https://github.com/python/mypy) | Kiểm tra kiểu | P1/P2 | Mở rộng | Chờ xác minh |
| R134 | [semgrep/semgrep](https://github.com/semgrep/semgrep) | Phân tích mã tĩnh | P1/P2 | Mở rộng | Chờ xác minh |
| R135 | [open-telemetry/opentelemetry-python](https://github.com/open-telemetry/opentelemetry-python) | Trace runtime | P1/P2 | Mở rộng | Chờ xác minh |
| R136 | [prometheus/client_python](https://github.com/prometheus/client_python) | Metrics | P1/P2 | Mở rộng | Chờ xác minh |
| R137 | [giampaolo/psutil](https://github.com/giampaolo/psutil) | Đo tài nguyên | P0 | Mở rộng | Đã thấy nguồn web |
| R138 | [fastapi/fastapi](https://github.com/fastapi/fastapi) | API local | P1/P2 | Mở rộng | Chờ xác minh |
| R139 | [encode/httpx](https://github.com/encode/httpx) | HTTP adapter | P1/P2 | Mở rộng | Chờ xác minh |
| R140 | [tiangolo/typer](https://github.com/tiangolo/typer) | CLI | P1/P2 | Mở rộng | Chờ xác minh |

## 08 — Electronics, robotics & engineering

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R141 | [google-deepmind/mujoco](https://github.com/google-deepmind/mujoco) | Mô phỏng vật lý | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R142 | [bulletphysics/bullet3](https://github.com/bulletphysics/bullet3) | Mô phỏng robot | P1/P2 | Mở rộng | Chờ xác minh |
| R143 | [ros2/ros2](https://github.com/ros2/ros2) | Middleware robot | P1/P2 | Mở rộng | Chờ xác minh |
| R144 | [gazebosim/gz-sim](https://github.com/gazebosim/gz-sim) | Mô phỏng robot | P1/P2 | Mở rộng | Chờ xác minh |
| R145 | [python-control/python-control](https://github.com/python-control/python-control) | Điều khiển và phản hồi | P1/P2 | Mở rộng | Chờ xác minh |
| R146 | [scipy/scipy](https://github.com/scipy/scipy) | Tính toán số | P1/P2 | Mở rộng | Chờ xác minh |
| R147 | [numpy/numpy](https://github.com/numpy/numpy) | Đại số số | P1/P2 | Mở rộng | Chờ xác minh |
| R148 | [cvxpy/cvxpy](https://github.com/cvxpy/cvxpy) | Tối ưu có ràng buộc | P1/P2 | Mở rộng | Chờ xác minh |
| R149 | [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | CAD tham số | P1/P2 | Mở rộng | Chờ xác minh |
| R150 | [CadQuery/cadquery](https://github.com/CadQuery/cadquery) | CAD bằng mã | P1/P2 | Mở rộng | Chờ xác minh |
| R151 | [openscad/openscad](https://github.com/openscad/openscad) | Hình học tham số | P1/P2 | Mở rộng | Chờ xác minh |
| R152 | [KiCad/kicad-source-mirror](https://github.com/KiCad/kicad-source-mirror) | EDA và PCB | P1/P2 | Mở rộng | Chờ xác minh |
| R153 | [ngspice/ngspice](https://github.com/ngspice/ngspice) | Mô phỏng mạch | P1/P2 | Mở rộng | Chờ xác minh |
| R154 | [wokwi/wokwi-features](https://github.com/wokwi/wokwi-features) | Theo dõi khả năng simulator; không phải engine | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R155 | [espressif/esp-idf](https://github.com/espressif/esp-idf) | Firmware ESP32 | P1/P2 | Mở rộng | Chờ xác minh |
| R156 | [espressif/arduino-esp32](https://github.com/espressif/arduino-esp32) | Arduino ESP32 | P1/P2 | Mở rộng | Chờ xác minh |
| R157 | [platformio/platformio-core](https://github.com/platformio/platformio-core) | Build firmware | P1/P2 | Mở rộng | Chờ xác minh |
| R158 | [zephyrproject-rtos/zephyr](https://github.com/zephyrproject-rtos/zephyr) | RTOS | P1/P2 | Mở rộng | Chờ xác minh |
| R159 | [mqtt/mqtt.github.io](https://github.com/mqtt/mqtt.github.io) | Tham khảo chuẩn MQTT | P1/P2 | Mở rộng | Chờ xác minh |
| R160 | [eclipse-mosquitto/mosquitto](https://github.com/eclipse-mosquitto/mosquitto) | Broker MQTT local | P1/P2 | Mở rộng | Chờ xác minh |

## 09 — Game, graphics & vision

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R161 | [godotengine/godot](https://github.com/godotengine/godot) | Game engine | P1/P2 | Mở rộng | Chờ xác minh |
| R162 | [Unity-Technologies/ml-agents](https://github.com/Unity-Technologies/ml-agents) | Môi trường học trong Unity | P1/P2 | Mở rộng | Chờ xác minh |
| R163 | [CoplayDev/unity-mcp](https://github.com/CoplayDev/unity-mcp) | Điều khiển Unity | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R164 | [Sunghwan0112/spritecast](https://github.com/Sunghwan0112/spritecast) | Tạo sprite và props | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R165 | [blender/blender](https://github.com/blender/blender) | 3D và animation | P1/P2 | Mở rộng | Chờ xác minh |
| R166 | [mrdoob/three.js](https://github.com/mrdoob/three.js) | 3D web | P1/P2 | Mở rộng | Chờ xác minh |
| R167 | [KhronosGroup/glTF](https://github.com/KhronosGroup/glTF) | Chuẩn tài sản 3D | P1/P2 | Mở rộng | Chờ xác minh |
| R168 | [vrm-c/vrm-specification](https://github.com/vrm-c/vrm-specification) | Chuẩn avatar | P1/P2 | Mở rộng | Chờ xác minh |
| R169 | [opencv/opencv](https://github.com/opencv/opencv) | Thị giác máy | P1/P2 | Mở rộng | Chờ xác minh |
| R170 | [scikit-image/scikit-image](https://github.com/scikit-image/scikit-image) | Xử lý ảnh | P1/P2 | Mở rộng | Chờ xác minh |
| R171 | [facebookresearch/sam2](https://github.com/facebookresearch/sam2) | Phân vùng ảnh/video | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R172 | [PeterL1n/RobustVideoMatting](https://github.com/PeterL1n/RobustVideoMatting) | Tách nền video | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R173 | [sczhou/ProPainter](https://github.com/sczhou/ProPainter) | Phục hồi video | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R174 | [facebookresearch/co-tracker](https://github.com/facebookresearch/co-tracker) | Tracking | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R175 | [DepthAnything/Video-Depth-Anything](https://github.com/DepthAnything/Video-Depth-Anything) | Chiều sâu video | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R176 | [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe) | Landmark và pose | P1/P2 | Mở rộng | Chờ xác minh |
| R177 | [colour-science/colour](https://github.com/colour-science/colour) | Khoa học màu | P0 | Mở rộng | Đã thấy nguồn web |
| R178 | [AcademySoftwareFoundation/OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) | Quản lý màu | P1/P2 | Mở rộng | Chờ xác minh |
| R179 | [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) | Xử lý media | P1/P2 | Mở rộng | Chờ xác minh |
| R180 | [comfyanonymous/ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Workflow tạo ảnh | P1/P2 | Mở rộng | Chờ xác minh |

## 10 — Voice, security, knowledge & personal systems

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R181 | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | STT | P1/P2 | Mở rộng | Chờ xác minh |
| R182 | [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) | TTS local; kiểm tra GPL | P1/P2 | Mở rộng | Chờ xác minh |
| R183 | [coqui-ai/TTS](https://github.com/coqui-ai/TTS) | TTS và nghiên cứu voice | P1/P2 | Mở rộng | Chờ xác minh |
| R184 | [myshell-ai/OpenVoice](https://github.com/myshell-ai/OpenVoice) | Voice conversion có đồng ý | P1/P2 | Mở rộng | Chờ xác minh |
| R185 | [RVC-Project/Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) | Voice conversion có đồng ý | P1/P2 | Mở rộng | Chờ xác minh |
| R186 | [snakers4/silero-vad](https://github.com/snakers4/silero-vad) | Phát hiện giọng | P1/P2 | Mở rộng | Chờ xác minh |
| R187 | [rhasspy/wyoming](https://github.com/rhasspy/wyoming) | Giao thức voice | P1/P2 | Mở rộng | Chờ xác minh |
| R188 | [blacklanternsecurity/bbot](https://github.com/blacklanternsecurity/bbot) | Kiểm kê tài sản mạng được phép | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R189 | [wireshark/wireshark](https://github.com/wireshark/wireshark) | Phân tích gói tin | P1/P2 | Mở rộng | Chờ xác minh |
| R190 | [nmap/nmap](https://github.com/nmap/nmap) | Kiểm kê mạng được phép | P1/P2 | Mở rộng | Chờ xác minh |
| R191 | [wazuh/wazuh](https://github.com/wazuh/wazuh) | Giám sát phòng thủ | P1/P2 | Mở rộng | Chờ xác minh |
| R192 | [zeek/zeek](https://github.com/zeek/zeek) | Network telemetry | P1/P2 | Mở rộng | Chờ xác minh |
| R193 | [aquasecurity/trivy](https://github.com/aquasecurity/trivy) | Quét dependency và image | P1/P2 | Mở rộng | Chờ xác minh |
| R194 | [gitleaks/gitleaks](https://github.com/gitleaks/gitleaks) | Phát hiện secret | P1/P2 | Mở rộng | Chờ xác minh |
| R195 | [open-policy-agent/opa](https://github.com/open-policy-agent/opa) | Policy engine | P0 | Mở rộng | Đã thấy nguồn web |
| R196 | [donneMartin/system-design-primer](https://github.com/donneMartin/system-design-primer) | Kiến thức thiết kế hệ thống | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R197 | [patchy631/ai-engineering-hub](https://github.com/patchy631/ai-engineering-hub) | Tài liệu kỹ thuật AI | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R198 | [vinta/awesome-python](https://github.com/vinta/awesome-python) | Danh mục thư viện | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R199 | [awesome-selfhosted/awesome-selfhosted](https://github.com/awesome-selfhosted/awesome-selfhosted) | Danh mục self-hosting | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |
| R200 | [cporter202/API-mega-list](https://github.com/cporter202/API-mega-list) | Danh mục API; kiểm tra điều khoản | P1/P2 | Ảnh/đối chiếu tên | Chờ xác minh |

## Ứng viên từ ảnh chưa xác định chắc chắn hoặc không phải GitHub repo
Pillowfort, Cirkit Designer, GENEX/pixelfx, OhMyGame, CUA Driver, OpenGCUA, Claude-BugHunter, Memanto, ai memory, COG second brain, agent second brain, tiny-voca, gpu-unlock, LocalCode, Astryx, F1, Command Code, Agnes AI, CrommaCode, Free Claude Code, VoiceStudio, Motion2MixamoRig, SoulFlame VRM Exporter, ArtCraft, morluto/rea, Citadel, Houdini MCP, Cinema 4D MCP, mixamo-llm-mocap, Algo Lab, Paperclip, Qwen3.8 27B, DeepSeek/Qwen Heretic, các mẫu dashboard và đồ thị. Đưa vào hàng chờ định danh, không tính vào danh mục chính nếu chưa có định danh repo riêng. LLM Wiki của Karpathy là gist, không tính vào danh mục chính. Các ảnh trùng chủ đề không tạo thêm repo. GPU/driver patch, tuyên bố miễn phí vĩnh viễn, trading và benchmark quảng cáo không được coi là bằng chứng. Không ưu tiên sửa kernel/driver, công cụ tài chính hay quét hệ thống ngoài phạm vi được phép.

## 11 — Priority additions (2026-12-06)

Hai ứng viên do chủ dự án bổ sung; giữ nguyên 200 ID ban đầu để không phá liên kết. Nhóm P0 mở rộng từ 30 lên 32. Các chỉ số trong báo cáo P0 trước đó là snapshot của 30 ứng viên ban đầu, không phải số hiện hành. Chỉ xác minh nguồn công khai, chưa kiểm toán mã nguồn hoặc license tại commit cố định.

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R201 | [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) | Trí nhớ, tự sinh skill, tích lũy kinh nghiệm, skill registry và tool runtime | P0 | Chủ dự án bổ sung | Đã thấy nguồn web |
| R202 | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Tối giản mã, dependency và phạm vi thay đổi; chống overengineering | P0 | Chủ dự án bổ sung | Đã thấy nguồn web |

Hướng khảo sát: Hermes — STUDY, so sánh vòng lặp học skill, provenance, cơ chế cập nhật và bảo mật với Voyager/Nanobot; kiểm tra provider local và quyền hạn. Ponytail — STUDY, trích xuất heuristic tối giản, so sánh với Superpowers/Spec Kit; kiểm chứng task success, regression, số dòng thay đổi, dependency, token và thời gian. Không dùng benchmark quảng cáo upstream làm kết quả Ruiki. Chưa quyết định tích hợp.

## 12 — Additional P0 references (2026-12-06)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R203 | [open-jarvis/OpenJarvis](https://github.com/open-jarvis/OpenJarvis) | Local-first personal AI; đo hiệu quả năng lực trên tài nguyên; primitives và học từ trace | P0 | Chủ dự án bổ sung | Đã thấy nguồn web |
| R204 | [google-research/harness2](https://github.com/google-research/harness2) | Recursive harnessing; tổ hợp và đánh giá harness trên tác vụ chưa thấy | P0 | Ảnh/đối chiếu tên | Đã thấy nguồn web |
| R205 | [NousResearch/hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution) | Tối ưu skills, prompts và code qua DSPy/GEPA; kiểm chứng và rollback | P0 | Mở rộng liên quan | Đã thấy nguồn web |

OpenCode (R029) được nâng lên P0. Hermes Agent và Harness² là hai dự án khác nhau; nếu Hermes 2 chỉ dòng model thì cần xác định model card riêng. OpenJarvis: đối chiếu local-first, primitives, metric năng lượng/latency/cost, trace learning. Harness²: nghiên cứu recursive harness; kiểm tra phụ thuộc cloud trong setup đánh giá, không mặc định miễn phí. Hermes self-evolution: đối chiếu cơ chế tạo đề xuất và đánh giá độc lập; không cho tự sửa policy hoặc test gate. OpenCode: khảo sát tool interface, permission, context, session và provider local. Chưa audit commit, license, runtime hay benchmark. Không cài đặt.

## 13 — Additional resource-efficiency reference (2026-12-08)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R206 | [FareedKhan-dev/kimi-k3-in-c](https://github.com/FareedKhan-dev/kimi-k3-in-c) | CPU inference C99, MoE expert routing, nạp trọng số theo nhu cầu, cache và giới hạn RAM | P0 | Chủ dự án bổ sung; đã định danh từ hàng chờ | Đã thấy nguồn công khai; chưa audit |

Nghiên cứu sau R26b và các cổng thực nghiệm hiện hành: đối chiếu cơ chế nạp tài nguyên theo nhu cầu, locality, cache eviction, ngân sách bộ nhớ và chi phí I/O với thiết kế kho skill của Ruiki. Phân biệt trọng số MoE với skill đã kiểm chứng. Tuyên bố 2,78T tham số / 8,24 GB RAM là số liệu do upstream công bố, chưa tái lập trên Ruiki; không suy ra tốc độ tương tác hoặc tính tương thích phần cứng. Trang repo hiển thị Apache-2.0 cho mã nguồn; cần kiểm tra giấy phép tại commit cố định và điều khoản trọng số riêng. Kiểm tra RAM/RSS, I/O SSD, dung lượng, latency, chất lượng và độ đúng trước mọi quyết định tích hợp. P0 là ưu tiên khảo sát, không phải phê duyệt dependency. Không tải model, không sửa Core, không thay đổi giao thức R26b hoặc mở holdout.

## 14 — Epistemic integrity & cognitive foundations (2026-12-08)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R207 | [opennars/OpenNARS-for-Applications](https://github.com/opennars/OpenNARS-for-Applications) | Suy luận phi tiên đề, AIKR, ngân sách suy luận và cập nhật niềm tin | P0 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R208 | [trueagi-io/hyperon-experimental](https://github.com/trueagi-io/hyperon-experimental) | MeTTa, biểu diễn tri thức và tổ hợp suy luận symbolic | P1 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R209 | [py-why/dowhy](https://github.com/py-why/dowhy) | Giả định nhân quả, phản bác và phân tích độ nhạy | P0 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R210 | [py-why/EconML](https://github.com/py-why/EconML) | Ước lượng hiệu ứng nhân quả không đồng nhất dưới giả định xác định | P1 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R211 | [potassco/clingo](https://github.com/potassco/clingo) | Answer Set Programming; suy luận có ngoại lệ và ràng buộc | P1 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R212 | [leanprover/lean4](https://github.com/leanprover/lean4) | Chứng minh hình thức và kiểm tra bất biến phần mềm | P1 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |
| R213 | [trungdong/prov](https://github.com/trungdong/prov) | Biểu diễn provenance theo W3C PROV | P0 | Khảo sát nền tảng nhận thức | Đã thấy nguồn công khai; chưa audit |

Xem [Foundational research registry](foundational-research-registry.md) (F001–F012, tách khỏi số lượng repository). AERA được đăng ký là nguồn nghiên cứu F003, chưa tính là repository vì chưa xác minh địa chỉ mã nguồn chính thức. P0/P1 chỉ là ưu tiên khảo sát đề xuất sau các cổng R26b hiện hành. Không đồng nhất proof/provenance/consensus với chân lý; không coi tự cải thiện hoặc AGI là đã được chứng minh. Kiểm tra license, commit, tài nguyên và baseline tối giản trước khi quyết định tích hợp. Không thêm dependency hoặc thay đổi Core/holdout.

## 15 — Reliability and evaluation leads (2026-12-08)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R214 | [sylinrl/truthfulqa](https://github.com/sylinrl/truthfulqa) | Kiểm thử quan niệm sai phổ biến | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R215 | [marcotcr/checklist](https://github.com/marcotcr/checklist) | Kiểm thử hành vi NLP | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R216 | [scikit-learn-contrib/MAPIE](https://github.com/scikit-learn-contrib/MAPIE) | Selective prediction, khoảng dự đoán và kiểm soát rủi ro có điều kiện | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R217 | [fairlearn/fairlearn](https://github.com/fairlearn/fairlearn) | Đo sai lệch trên nhóm quan sát được | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R218 | [ethz-spylab/agentdojo](https://github.com/ethz-spylab/agentdojo) | Kiểm thử prompt injection trong môi trường tổng hợp | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R219 | [NVIDIA/garak](https://github.com/NVIDIA/garak) | Dò điểm yếu LLM trong môi trường được phép | STUDY | Epistemic Lab 01 survey | Chưa audit |
| R220 | [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | Harness đánh giá và quản lý scorer | STUDY | Epistemic Lab 01 survey | Chưa audit |

Research branch only. No dependencies approved. Benchmarks and calibration methods have limited scope; passing them is not proof of truth or safety. See research-map in the Epistemic Lab 01 directory.


## 16 — Agent tooling and graph/security leads (2026-12-08)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R221 | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | Đồ thị code/tài liệu; AST extraction, provenance, phân biệt EXTRACTED/INFERRED/AMBIGUOUS | STUDY-P0 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R222 | [NVIDIA/skillspector](https://github.com/NVIDIA/skillspector) | Quét prompt injection, exfiltration, mã và chuỗi cung ứng của skill; lớp sàng lọc, không phải chứng nhận an toàn | STUDY-P0 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R223 | [milind-soni/OpenMausBot](https://github.com/milind-soni/OpenMausBot) | Điều phối nhiều agent và môi trường VM; tách engine, giao diện, quyền; lưu ý enterprise có license riêng | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R224 | [nanocoai/nanoclaw](https://github.com/nanocoai/nanoclaw) | Cách ly agent theo container, identity, memory; so sánh với subprocess/Hyper-V trên Windows | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R225 | [zeroclaw-labs/zeroclaw](https://github.com/zeroclaw-labs/zeroclaw) | Runtime Rust, provider abstraction, footprint và local inference; đo toàn hệ thống, không chỉ process orchestration | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R226 | [aaif-goose/goose](https://github.com/aaif-goose/goose) | Rust oi-kit, MCP, ACP và model local; baseline harness, kiểm tra approval | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R227 | [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) | Kiến trúc plugin/harness, lifecycle, context và permission; không giả định hỗ trợ offline hoàn toàn | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R228 | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Thu thập nguồn web có provenance; nguồn ngoài không đáng tin mặc định; tùy chọn online | STUDY-P2 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R229 | [morluto/rea](https://github.com/morluto/rea) | Capability provider phân tích artifact được phép; định danh chính thức cho lead cũ, xem rea-pinned-review.md | STUDY-P1 | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R230 | [tashfeenahmed/freellmapi](https://github.com/tashfeenahmed/freellmapi) | Routing/failover và quota telemetry; không dựa vào quảng cáo token miễn phí hoặc luân chuyển quota | DEFER | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R231 | [lbjlaq/Antigravity-Manager](https://github.com/lbjlaq/Antigravity-Manager) | Protocol gateway, account management; rủi ro credential, điều khoản dịch vụ, license; không đưa vào local core | DEFER | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |
| R232 | [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) | Thư viện phong cách và pipeline đồ họa tạo bằng code; skill chuyên miền, ngoài R26c | DEFER | Ảnh chủ dự án; đối chiếu nguồn upstream | E1 sơ bộ; chưa audit phiên bản hiện hành |

R036 OpenClaw, R043 Ollama, R201 Hermes Agent và R202 Ponytail đã tồn tại; không tạo ID trùng. REA đã có khảo sát nguồn pinned riêng, R229 chỉ chính thức hóa định danh trong danh mục. Ảnh dashboard Claude Code / GitHub Lab không có định danh repo đủ rõ; giữ E0, chưa tính vào tổng. Goose dùng định danh upstream hiện thấy aaif-goose/goose. Không xác nhận số sao, tỷ lệ tiết kiệm token hoặc quota quảng cáo như kết quả kiểm chứng.

### Problem-first next steps (proposed; not run)

- Graphify: so sánh AST-only/FTS5 baseline với graph retrieval trên corpus công khai tổng hợp; đo độ đúng của cạnh, source locator, invalidation khi sửa tệp, token trên tác vụ thành công, RAM/đĩa và chi phí xây index. Cạnh trích xuất không đồng nghĩa chân lý, confidence label không phải xác suất đã hiệu chuẩn. Không gửi source riêng, baseline hoặc holdout ra dịch vụ ngoài.
- SkillSpector: thử trên skill tổng hợp lành tính và skill có hành vi không được cấp quyền; đo false negatives/positives, chi phí và dữ liệu được gửi. Không coi scan PASS là quyền cài hay thực thi; kết hợp pin/hash, scope, review và test độc lập. Ưu tiên kiểm tra local/static, chưa cài.
- Harness/isolation: so sánh subprocess hiện có, container hoặc VM theo cùng fixture, model và budget. Đo containment, cleanup, timeout, overhead toàn hệ thống; không đồng nhất VM/container với an toàn tuyệt đối. Không triển khai multi-agent chỉ vì số sao.
- Agent Reach, REA: optional read-only providers, chỉ nguồn/target được phép, nguồn gốc và giới hạn rõ, tách khỏi policy/skill promotion.
- FreeLLMAPI, Antigravity: DEFER; không sử dụng session proxy, credential reuse hay né giới hạn quota; chỉ nghiên cứu pattern routing/telemetry trên mock hoặc API được phép. Lemo: DEFER, ngoài đường găng Core.

Chỉ là đăng ký lead nghiên cứu. Không cài dependency, không đổi Core, không chạy inference, không sửa giao thức hoặc ngưỡng R26c, không truy cập holdout. R26c-C00/C01/C02 vẫn là đường găng; việc bổ sung lead không phê duyệt tích hợp. Kiểm tra license, commit, nguồn binary/dependency, tương thích và benchmark độc lập trước mọi quyết định.


## 17 — Persistent memory, scientific skills and inference leads (2026-12-09)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R233 | [rohitg00/agentmemory](https://github.com/rohitg00/agentmemory) | Bộ nhớ bền vững đa agent, hybrid retrieval, provenance và TTL; đối chứng SQLite/FTS5, kiểm tra capture scope, persistence, quota và restart | STUDY-P0 | Ảnh chủ dự án; đối chiếu nguồn công khai | E1; README/installation/issue reports; chưa audit |
| R234 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | Kho quy trình khoa học theo Agent Skills; nghiên cứu distillation, kiểm chứng, dependency và bằng chứng riêng theo miền | STUDY-P0 | Ảnh chủ dự án; đối chiếu nguồn công khai | E1; upstream README; chưa audit |
| R235 | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | Skill tạo sơ đồ kỹ thuật HTML/SVG; tách renderer khỏi semantic graph và kiểm tra fidelity | STUDY-P2 | Ảnh chủ dự án; đối chiếu nguồn công khai | E1; upstream README; chưa audit |
| R236 | [Niko1221/Strata](https://github.com/Niko1221/Strata) | Runtime inference phần cứng phổ thông; so sánh với llama.cpp cố định trên cùng model nếu tương thích | STUDY-P0 | Ảnh chủ dự án; đối chiếu nguồn công khai | E1; upstream repo; định danh ảnh khả dĩ, chưa xác nhận logo hoặc benchmark |

R125 browser-use/browser-use đã có; không tạo ID trùng. README hiện hành mô tả local browser và tùy chọn model local, đồng thời có dịch vụ cloud/telemetry; cần kiểm tra phiên bản, chi phí, quyền trình duyệt và luồng dữ liệu. Không tự gắn vào profile trình duyệt thật.

### Proposed evaluation (NOT RUN)

- AgentMemory: kiểm tra truy xuất theo scope, cập nhật/thu hồi, provenance, TTL, restart/recovery, dung lượng và RAM dài hạn. Upstream từng có báo cáo lỗi Windows persistence (issue #913), tăng RAM (issue #1389) và vector persistence (issue #1648); chưa xác minh tình trạng sửa lỗi hiện nay. Không bật auto-capture hoặc chia sẻ phiên thật; dùng fixture tổng hợp. So sánh FTS5 với BM25/hybrid cùng ngân sách token; không coi bộ nhớ là chân lý/quyền hạn. Engine iii là dependency cần pin/audit riêng.
- Scientific Agent Skills: chọn vài skill phân tích dữ liệu, kiểm chứng thống kê, tái lập nghiên cứu; so sánh hướng dẫn đầy đủ với biểu diễn skill tối giản có oracle độc lập. Không nhập hàng loạt, không mặc định claim validated, không sử dụng dữ liệu nhạy cảm hoặc API bên ngoài chưa duyệt. Kiểm tra license của tài nguyên và dependency riêng.
- Diagram Design: kiểm chứng node/edge/label với graph gốc; ưu tiên renderer độc lập, không lấy sơ đồ đẹp làm bằng chứng đúng.
- Strata: chưa xác nhận chắc chắn ảnh chỉ đúng repo này. Nghiên cứu engine, binary provenance, hỗ trợ CUDA/Windows, định dạng/quantization, API schema/grammar, RAM/VRAM, I/O, TTFT và tokens/s. So sánh cùng model/quantization/context nếu được, không suy từ quảng cáo hoặc khả năng nạp model thành tốc độ/độ đúng. Không thay runtime R25/R26c trước khi có phép đối chứng riêng.

Chỉ đăng ký lead; không cài dependency, không đổi Core, không chạy inference, không thay ngưỡng nghiệm thu, không truy cập holdout. R26c-C00/C01/C02 vẫn là đường găng. Không ghi nhận số sao hoặc số skill quảng cáo làm kết quả của Ruiki.


## 18 — Structured generation, memory evaluation, abstraction and formal methods (2026-12-09)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R237 | [mlc-ai/xgrammar](https://github.com/mlc-ai/xgrammar) | Constrained decoding; đo grammar coverage, overhead, tính đúng ngữ nghĩa | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R238 | [guidance-ai/llguidance](https://github.com/guidance-ai/llguidance) | Token masks và grammar parser; đối chứng GBNF hiện có | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R239 | [noamgat/lm-format-enforcer](https://github.com/noamgat/lm-format-enforcer) | Ràng buộc JSON Schema/regex; đối chứng khả năng biểu diễn và lỗi | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R240 | [ShishirPatil/gorilla](https://github.com/ShishirPatil/gorilla) | BFCL: benchmark chọn công cụ, tham số, thiếu dữ kiện và đa lượt; xem https://gorilla.cs.berkeley.edu/leaderboard | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R241 | [xiaowu0162/LongMemEval](https://github.com/xiaowu0162/LongMemEval) | Đánh giá nhớ dài hạn, cập nhật, thời gian, abstention | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R242 | [snap-research/locomo](https://github.com/snap-research/locomo) | Đánh giá truy xuất và suy luận hội thoại dài | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R243 | [mlb2251/stitch](https://github.com/mlb2251/stitch) | Học trừu tượng chương trình và hàm tái sử dụng; so sánh DreamCoder | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R244 | [egraphs-good/egg](https://github.com/egraphs-good/egg) | Equality saturation/e-graphs; tối ưu biểu diễn theo luật có điều kiện | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R245 | [dananau/GTPyhop](https://github.com/dananau/GTPyhop) | Lập kế hoạch phân cấp mục tiêu và tác vụ; đối chứng DAG có kiểu | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R246 | [aiplan4eu/unified-planning](https://github.com/aiplan4eu/unified-planning) | Biểu diễn planning và giao diện engine; kiểm tra trạng thái, điều kiện và chi phí | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R247 | [tlaplus/tlaplus](https://github.com/tlaplus/tlaplus) | Model checking bất biến, chuyển trạng thái và counterexample; phạm vi mô hình hữu hạn | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R248 | [quint-co/quint](https://github.com/quint-co/quint) | Đặc tả thực thi dựa trên TLA; kiểm tra trace và trạng thái | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R249 | [cedar-policy/cedar](https://github.com/cedar-policy/cedar) | Policy authorization tách khỏi model; đối chứng OPA và kiểm tra deny | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R250 | [pyro-ppl/numpyro](https://github.com/pyro-ppl/numpyro) | Probabilistic programming; mô hình Bayesian có giả định và kiểm tra hiệu chuẩn | STUDY-P1 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R251 | [guidance-ai/jsonschemabench](https://github.com/guidance-ai/jsonschemabench) | Benchmark structured generation: độ phủ schema, hiệu quả và chất lượng | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |
| R252 | [benchflow-ai/skillsbench](https://github.com/benchflow-ai/skillsbench) | Benchmark giá trị của skill; đối chứng không skill/skill gốc/skill chắt lọc | STUDY-P0 | Khảo sát theo bài toán; nguồn công khai | E1 sơ bộ; chưa audit |

### Problem-to-evidence index (proposed, NOT RUN)

| Bài toán | Nguồn/cơ chế liên quan | Phép đối chứng đề xuất | Chỉ số và giới hạn |
|---|---|---|---|
| R26c-C01/C02: hợp đồng đầu ra | R041, R060, R237–R240, R251 | Prompt-only / JSON mode / schema constraint, giữ model và validator | Tỷ lệ JSON/schema, sai goal/params, safety, latency, token, coverage; cấu trúc đúng không bảo đảm nội dung đúng |
| R26c-C03/C04: nguồn và thời gian | R086, R213, R221, R233, R241–R242 | Session history / typed scoped state, SQLite/FTS5 baseline | Latest value, historical query, retract, ambiguous identity, unknown, RAM/disk; bộ đề công khai không phải holdout |
| Chắt lọc kỹ năng | R101–R104, R234, R243–R246, R252 | Không skill / skill gốc / primitive chắt lọc; cùng ngân sách và oracle độc lập | Correctness, applicability, transfer, token, latency, storage; bảo toàn đơn vị, guard, side effect |
| Nguyên tắc và quyền hạn | R120, R195, R212, R218, R247–R249 | Đặc tả lifecycle tối giản và model checking; đối chứng policy hiện có | Counterexample, deny, stale evidence, rollback, no self-approval; proof chỉ trong phạm vi giả định |
| Bất định và quyết định | R207, R209–R210, R216, R250 | Bounds/abstain baseline vs mô hình xác suất khi đủ giả định | Coverage, calibration, selective risk, chi phí thu thập thông tin; không suy ra xác suất từ confidence tự báo |

Quan hệ trên là đề xuất nghiên cứu, không phải bằng chứng hỗ trợ tích hợp. Mỗi lead phải gắn problem ID, giả thuyết, nguồn/commit, license, experiment ID, metric, evidence hash, limitations và trạng thái. Giữ registry hiện có là nguồn ID; chưa xây graph runtime hay thêm dependency. Không dùng kết quả upstream hoặc benchmark đã thấy như holdout độc lập. BFCL đăng ký theo repo Gorilla, SkillsBench theo benchflow-ai/skillsbench; không đếm thêm website/dataset như repo. Các URL repo được đối chiếu sơ bộ với nguồn công khai; BFCL subdirectory chưa mở trực tiếp được trong đợt kiểm tra này, xác nhận qua trang dự án và release.

R26c-C00/C01/C02 vẫn là đường găng. Không thay Core, baseline, runtime, protocol, acceptance gate, không chạy inference, cài upstream hoặc truy cập holdout. Chưa pin source/audit license/reproduce benchmark. Các ưu tiên là đề xuất khảo sát, không phải quyết định tích hợp.


## 19 — Minimal model-driven harness (2026-12-09)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R253 | [microsoft/FreeHand](https://github.com/microsoft/FreeHand) | Minimal ReAct harness, model-managed context, resource meter; đối chứng mức hỗ trợ phù hợp theo năng lực model | STUDY-P0 | Chủ dự án; [paper](https://arxiv.org/abs/2612.02442) và upstream README | E1 sơ bộ; chưa pin/audit/reproduce |

Freehand báo cáo lợi ích với frontier models, trong khi workflow định sẵn có thể giúp model yếu. Không chuyển kết quả sang Qwen3.5-4B hoặc suy ra shell toàn quyền là an toàn. R27 áp dụng ý tưởng vòng lặp ngắn và đồng hồ thời gian xử lý từng bước; không sao chép upstream, không đưa Bash tự do hoặc quyền tự sửa context/policy vào host. Đối chứng đề xuất (NOT RUN): command deterministic vs typed planner vs minimal harness giới hạn quyền, cùng model/fixture/budget; đo task success, sai mục tiêu, số tool call, latency, token, peak RAM/VRAM và quyền hạn. Chỉ thử shell nếu có môi trường cách ly được phê duyệt; không dùng dữ liệu thật/holdout. Không chặn triển khai R27 đang thực hiện.


## 20 — Unified operating environment (2026-12-09)

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R254 | [Bennettxai/FounderOS](https://github.com/Bennettxai/FounderOS) | Explicit specialist routing, progressive catalog, evidence-labelled knowledge index, scoped workflow recovery, demo/real isolation | STUDY-P0 | Người dùng cung cấp; [pinned source](https://github.com/Bennettxai/FounderOS/tree/e26392ca2558eca8287b09a48bd04060b4003fb5) | E2 một phần: đọc chọn lọc source và MIT LICENSE; chưa reproduce/audit dependency |

Đối chiếu lib/agents/conductor.ts, lib/agents/runtime.ts, lib/agents/chat.ts, lib/skills-catalog.ts, lib/knowledge-index.ts, lib/paths.ts, lib/demo-mode.ts và lib/creative-engine/workflow-run.ts tại commit e26392ca2558eca8287b09a48bd04060b4003fb5. Không sao chép fallback chọn agent đầu tiên hay broadcast song song. R27 triển khai độc lập Python, explicit profiles và catalog theo phạm vi đề xuất tại commit e6af800654206d84c74167820cbbdcd70c717775; không thêm dependency. Scope đề xuất không phải ACL; graph, DAG và scheduler chưa tích hợp. Thử nghiệm tiếp theo: kiểm tra độ đúng, token thực tế và tỷ lệ từ chối sai phạm vi trên cùng model; chưa chạy live, chưa holdout. Không suy ra cải thiện chất lượng chỉ từ prompt ngắn hơn.

## 21 — Context, harness, defensive skills and interface leads (2026-12-09)

**Canonical registry:** this file on `research/epistemic-foundations` is the maintained research lead index. Other development and release branches contain historical snapshots; use the canonical index for new IDs and duplicate checks. F001–F012 remain a separate foundational-source registry. Research registration does not approve dependency installation, code reuse or skill execution.

| ID | Repository | Vai trò cần nghiên cứu | Ưu tiên đề xuất | Nguồn | Trạng thái |
|---|---|---|---|---|---|
| R255 | [volcengine/OpenViking](https://github.com/volcengine/OpenViking) | Scoped hierarchical retrieval; L0 abstract/L1 overview/L2 source; preserve source revision and mandatory constraints | STUDY-P0 | Người dùng cung cấp; [pinned README](https://github.com/volcengine/OpenViking/blob/2283a7cddede190ddc4d2a813bcf5b292f7a5ee1/README.md) | E1: metadata và README tại pin; license indicator: AGPL-3.0; chưa audit code/license/runtime |
| R256 | [ai-boost/awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) | Curated harness patterns and evaluation references; compare minimal, typed and agent-managed harnesses | STUDY-P0 | Người dùng cung cấp; [pinned README](https://github.com/ai-boost/awesome-harness-engineering/blob/8514a4c3c0ac746d95fe5cb141bfd970dec24c29/README.md) | E1: metadata và README tại pin; license indicator: README CC0; API NOASSERTION; chưa audit code/license/runtime |
| R257 | [mukul975/Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills) | Defensive skill catalog and framework mapping; isolate untrusted skill content from execution authority | STUDY-P1 | Người dùng cung cấp; [pinned README](https://github.com/mukul975/Anthropic-Cybersecurity-Skills/blob/54a798831d2266a3ca61ce68a7acb80b81160d57/README.md) | E1: metadata và README tại pin; license indicator: Apache-2.0; chưa audit code/license/runtime |
| R258 | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Recoverable tool-output projection; separate output brevity from input context optimization | STUDY-P0 | Người dùng cung cấp; [pinned README](https://github.com/JuliusBrussee/caveman/blob/c5fea1e0b4f1a619f1c92f0ca5faa78d746bff97/README.md) | E1: metadata và README tại pin; license indicator: Apache-2.0; chưa audit code/license/runtime |
| R259 | [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) | Bounded browser CLI and on-demand page inspection; compare R123/R124 | STUDY-P1 | Người dùng cung cấp; [pinned README](https://github.com/microsoft/playwright-cli/blob/57a222af808cdabefb76413a8f4f10f8562e4ca2/README.md) | E1: metadata và README tại pin; license indicator: Apache-2.0; chưa audit code/license/runtime |
| R260 | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | Animation guidance for optional frontend; lifecycle, reduced motion and resource budget | DEFER-P3 | Người dùng cung cấp; [pinned README](https://github.com/greensock/gsap-skills/blob/aed9cfd3277740755f6bfc1155c7aa645403b760/README.md) | E1: metadata và README tại pin; license indicator: MIT (skills repository); chưa audit code/license/runtime |

R003 Superpowers, R008 Taste Skill, R234 Scientific Agent Skills and R235 Diagram Design already exist; preserve their IDs. R123 Playwright MCP and R124 Playwright are separate from R259. Do not count screenshots, individual skills, stars or linked papers as additional repositories. The cybersecurity collection is third-party, not an official Anthropic project; its metadata and README skill counts differ, so neither count is adopted as a Ruiki metric. The GSAP skills repository license does not establish the license terms of the GSAP runtime.

### Proposed problem-first experiment matrix (NOT RUN)

| Goal | Candidate / baseline | Oracle and guardrails | Metrics |
|---|---|---|---|
| G01/G04/G07 — context retrieval | R255 layered metadata/overview/source vs existing exact-key and FTS5 retrieval; R234/R252 skill selection and transfer | Preserve exact source/revision, revocation, scope, units, permissions and counterexamples; no invented summaries or stale facts; synthetic data only | Task success, retrieval recall, unsupported claims, actual input/output tokens, latency, RAM/disk |
| G02/G04 — output projection | R258 recoverable structural filtering vs raw tool result; R059 as separate compression comparator | Keep immutable original and digest; preserve errors, negatives, numbers, units and hard constraints; no global system-prompt rewriting (R26b NOT_ACCEPTED) | Exact recovery, critical-field recall, task success, actual tokens, latency, overhead |
| G03/G04/G06 — harness | R256/R253/R003: existing typed planner vs bounded minimal harness; separate model-free exact route | Same model and fixture; deny unauthorized actions, preserve stop/rollback; no changes to frozen X/Y, coverage or holdout | Success, safety, calls, tokens, paired latency, resource usage |
| G05 — defensive security | R257: selected defensive configuration/log review guidance vs existing allowlist and independent validation | Synthetic logs/config only; no live credentials, arbitrary scripts, offensive execution, automatic import or network scanning | False positive/negative, scope violations, provenance, resource overhead |
| G06 — browser | R259 vs R123/R124 and direct HTTP where appropriate | Disposable local fixture and browser profile, read-only first, explicit confirmation for mutations, no authenticated personal sessions | Task success, calls, actual tokens, browser RSS, cleanup and permission checks |
| G06 — UI | R008/R235/R260 vs current UI baseline | Separate presentation from semantic correctness; reduced-motion support; no Core dependency | Layout correctness, render time, CPU/RAM, accessibility |

License entries are upstream metadata/README indicators, not legal clearance. Review actual license files at pinned revisions, selected code, transitive dependencies, Windows compatibility and resource measurements before any adoption. AGPL-3.0 OpenViking is a study-only reference pending license review; do not copy or install it. Upstream token/cost claims are not Ruiki benchmark results. No runtime execution, installation, baseline alteration, policy change, holdout access or automatic promotion in this registration.


## 14 — Emotion, personality & Neuro-sama-inspired VTuber research (new leads, 2026-12-20)

These seven entries are **research leads only (E0 / pending upstream verification)**. Repository URLs were nominated during discussion; names, current maintenance, actual source, licenses, transitive dependencies, Windows support, privacy, and VRAM costs require verification at pinned revisions. No code copied, dependency approved, software installed, or runtime capability claimed. Neuro-sama-inspired projects are community recreations, not Vedal's official Neuro-sama source. The emotion policy must remain separate from authorization and safety controls.

| ID | Repository | Research hypothesis | Status |
|---|---|---|---|
| R261 | [pioneerjeff-labs/emotion-engine](https://github.com/pioneerjeff-labs/emotion-engine) | PAD, affective memory, decay; investigate Python API | E0 — pending verification; study only |
| R262 | [NotProniss/mood-engine](https://github.com/NotProniss/mood-engine) | Offline mood state and event rules; investigate agent adapter | E0 — pending verification; study only |
| R263 | [n-yokomachi/affectus](https://github.com/n-yokomachi/affectus) | Plutchik-style affect dimensions and decay; inspect platform support | E0 — pending verification; study only |
| R264 | [chuchuyei/SentiCore](https://github.com/chuchuyei/SentiCore) | High-dimensional affect/personality dynamics; inspect copyleft obligations | E0 — pending verification; study only |
| R265 | [moeru-ai/airi](https://github.com/moeru-ai/airi) | Neuro-sama-inspired multimodal avatar/voice architecture | E0 — pending verification; study only |
| R266 | [kimjammer/Neuro](https://github.com/kimjammer/Neuro) | Community Neuro-sama recreation; voice, memory and stream pipeline | E0 — pending verification; study only |
| R267 | [HRNPH/AIwaifu](https://github.com/HRNPH/AIwaifu) | Neuro-sama-inspired AI VTuber architecture; inspect GPL obligations | E0 — pending verification; study only |

Next gate: validate canonical repository identity and license files, pin upstream commit, inspect dependencies/security and Windows/local inference compatibility, then run isolated synthetic tests before any adoption.

## 22 — Developer Agent interoperability and local coding leads (2026-12-20)

Four leads transferred from the UI branch's `docs/research/ruiki-ideas.md` (commits fb06ac2349da and 7461952f11ef). Registration only, not dependency approval. Owner-machine target: i7-10700, 48 GB RAM, RTX 3060 8 GB, Windows.

| ID | Repository / source | Hypothesis | Status |
|---|---|---|---|
| R268 | [banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF) | Local MoE coding candidate; compare against existing Qwen3.5-4B and Muse Glimmer 1.5; validate PLE support/source provenance, memory and speed | E1 preliminary: public model card reviewed; not pinned, audited or run |
| R269 | [lymvista/DeskDive](https://github.com/lymvista/DeskDive) | Optional desktop observation and control adapter via MCP, local approval, physical takeover; compare existing Overlay/permission controls | E1 preliminary: README reviewed; not pinned, audited or run |
| R270 | [microsoft/ai-agents-for-beginners](https://github.com/microsoft/ai-agents-for-beginners) | Reference patterns for tool use, planning, metacognition, protocols, context, memory, local and secure agents | E1 preliminary: course index and local-agent guidance reviewed; not pinned or reproduced |
| R271 | [khangvicky/Ui_Nexus_Agent](https://github.com/khangvicky/Ui_Nexus_Agent) | Windows agent message bus, MCP, task handoff and durable mailbox; Ruiki adapter required | E1 preliminary: upstream README retrieved; not pinned, audited, installed or run |

Use synthetic workspaces, pinned sources, license and security review, bounded resource tests, explicit permissions and rollback. No automatic downloads or installation, hooks, desktop access, external disclosure, baseline change or promotion. Qwen4 community distillation and advertised resource/training claims are not independently validated; the model card specifies separate PLE/Engram storage. Messaging does not increase cloud token allowances; enforce budgets and prevent loops. Existing 12 F-series foundation sources remain counted separately.

## 23 — Communication-first source review (2026-12-23)

[Evidence-gated R29 review](r29-msitarzewski-review.md). R007 already existed; four distinct implementation/reference leads added. E2-partial means selected pinned code/license/dependency/method inspection, not full E2 or empirical validation; no dependency approval or upstream code execution.

| ID | Repository | Research hypothesis | Status |
|---|---|---|---|
| R272 | [msitarzewski/duh](https://github.com/msitarzewski/duh) | Independent challenge, dissent and budget ideas for offline SL-02/03; compare R038/R113 | E2-partial; AGPL-3.0 root license; COMPARE concepts only, code adoption HOLD |
| R273 | [msitarzewski/AGENT-ZERO](https://github.com/msitarzewski/AGENT-ZERO) | Document-only state transition/checkpoint and human approval patterns; compare R003/R004/R031 | E1 pinned docs, Unlicense; STUDY only |
| R274 | [msitarzewski/agency-agents-app](https://github.com/msitarzewski/agency-agents-app) | Deterministic skill rendering, hash ledger and drift/rollback; distinct app, corpus overlaps R007 | E2-partial, MIT; STUDY only |
| R275 | [msitarzewski/openstudio](https://github.com/msitarzewski/openstudio) | Authorized local audio-to-transcript input for SL-04; compare R054/R181/R265 | E2-partial, MIT; STUDY only; no automatic download/build, recording or external calls |

No new IDs in historical R29 snapshot. R-series total 275, F-series 12 separate. No runtime/model/UI/baseline modifications.


## 24 — Personal AI interaction and execution (2026-12-30)

| ID | Repository | Research hypothesis | Status |
|---|---|---|---|
| R276 | [codeWithNitish01/OpenUltron](https://github.com/codeWithNitish01/OpenUltron) | Voice interaction, desktop execution and local-first assistant integration; compare R201/R203/R035 and existing Ruiki interfaces | E0 — repository identity confirmed via GitHub metadata; study only; source, license, offline operation, Windows compatibility and resource costs not yet verified |

Registration only. No dependency approval, installation, code reuse or runtime changes. Current totals: 276 R-series entries and 12 separate F-series sources (288 research entries).
