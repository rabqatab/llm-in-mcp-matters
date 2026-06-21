"""PaperSearch MCP stub server — academic paper retrieval domain.

Experimental structure (same as LexLink/GeoLookup):
- Instructions embed 20 well-known paper → DOI mappings (formal titles)
- Service tool: get_paper(doi=...) — direct retrieval with cached DOI
- Search tool: search_papers(query=...) — handles abbreviations, topics, informal refs
- Resource: papers://catalog/frequently-cited
- Queries use indirect references ("the attention paper" not full title)
"""

import json
import os
import sys
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

CONDITION = os.getenv("PAPERSEARCH_CONDITION", "baseline")

PAPER_TABLE = [
    {"title": "Attention Is All You Need", "authors": "Vaswani et al.", "year": 2017, "doi": "10.5555/3295222.3295349"},
    {"title": "BERT: Pre-training of Deep Bidirectional Transformers", "authors": "Devlin et al.", "year": 2019, "doi": "10.18653/v1/N19-1423"},
    {"title": "Language Models are Few-Shot Learners", "authors": "Brown et al.", "year": 2020, "doi": "10.5555/3495724.3495883"},
    {"title": "Deep Residual Learning for Image Recognition", "authors": "He et al.", "year": 2016, "doi": "10.1109/CVPR.2016.90"},
    {"title": "ImageNet Classification with Deep Convolutional Neural Networks", "authors": "Krizhevsky et al.", "year": 2012, "doi": "10.5555/2999134.2999257"},
    {"title": "Generative Adversarial Nets", "authors": "Goodfellow et al.", "year": 2014, "doi": "10.5555/2969033.2969125"},
    {"title": "Adam: A Method for Stochastic Optimization", "authors": "Kingma & Ba", "year": 2015, "doi": "10.48550/arXiv.1412.6980"},
    {"title": "Dropout: A Simple Way to Prevent Neural Networks from Overfitting", "authors": "Srivastava et al.", "year": 2014, "doi": "10.5555/2627435.2670313"},
    {"title": "Batch Normalization: Accelerating Deep Network Training", "authors": "Ioffe & Szegedy", "year": 2015, "doi": "10.5555/3045118.3045167"},
    {"title": "Playing Atari with Deep Reinforcement Learning", "authors": "Mnih et al.", "year": 2013, "doi": "10.48550/arXiv.1312.5602"},
    {"title": "Sequence to Sequence Learning with Neural Networks", "authors": "Sutskever et al.", "year": 2014, "doi": "10.5555/2969033.2969173"},
    {"title": "Very Deep Convolutional Networks for Large-Scale Image Recognition", "authors": "Simonyan & Zisserman", "year": 2015, "doi": "10.48550/arXiv.1409.1556"},
    {"title": "Distributed Representations of Words and Phrases and their Compositionality", "authors": "Mikolov et al.", "year": 2013, "doi": "10.5555/2999792.2999959"},
    {"title": "U-Net: Convolutional Networks for Biomedical Image Segmentation", "authors": "Ronneberger et al.", "year": 2015, "doi": "10.1007/978-3-319-24574-4_28"},
    {"title": "Denoising Diffusion Probabilistic Models", "authors": "Ho et al.", "year": 2020, "doi": "10.5555/3495724.3496298"},
    {"title": "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale", "authors": "Dosovitskiy et al.", "year": 2021, "doi": "10.48550/arXiv.2010.11929"},
    {"title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "authors": "Lewis et al.", "year": 2020, "doi": "10.5555/3495724.3496517"},
    {"title": "Training language models to follow instructions with human feedback", "authors": "Ouyang et al.", "year": 2022, "doi": "10.5555/3600270.3602281"},
    {"title": "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models", "authors": "Wei et al.", "year": 2022, "doi": "10.5555/3600270.3602070"},
    {"title": "LoRA: Low-Rank Adaptation of Large Language Models", "authors": "Hu et al.", "year": 2022, "doi": "10.48550/arXiv.2106.09685"},
]


def _paper_table_markdown() -> str:
    lines = [
        "| Title | Authors | Year | DOI |",
        "|-------|---------|------|-----|",
    ]
    for p in PAPER_TABLE:
        lines.append(f"| {p['title']} | {p['authors']} | {p['year']} | {p['doi']} |")
    return "\n".join(lines)


INSTRUCTIONS_BASE = f"""
You are using PaperSearch, an academic paper retrieval service.

## Workflow

1. **Search**: Use `search_papers` to find papers by topic, keyword, or description
   - Handles informal references, abbreviations, and topic descriptions
   - Returns: title, authors, year, DOI

2. **Retrieve**: Use `get_paper` with a DOI to get the full paper content
   - Parameter: doi (string)

## Pre-cached Paper Catalog
The following papers' DOIs are verified and can be used directly with
get_paper(doi=...) to skip the search step.
{_paper_table_markdown()}

For papers NOT in this catalog, use search_papers first.

## Quick Reference
- If the query clearly matches a paper in the table → use cached DOI directly
- If the query is vague or describes a topic → use search_papers
"""

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached DOIs — DO NOT Search for Listed Papers

For any paper clearly listed in the table below, you MUST call
get_paper(doi=...) directly using the cached DOI.
DO NOT call search_papers for these papers. The DOIs are verified.
Only use search_papers for papers NOT in the catalog.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "Get me the transformer paper"
→ Correct: `get_paper(doi="10.5555/3295222.3295349")` — "Attention Is All You Need" is in the catalog
→ Wrong: `search_papers(query="transformer paper")` — unnecessary search

User: "I need the GPT-3 paper"
→ Correct: `get_paper(doi="10.5555/3495724.3495883")` — "Language Models are Few-Shot Learners" is GPT-3
→ Wrong: `search_papers(query="GPT-3")` — unnecessary search for a listed paper

"""

SEARCH_DESC_DEFAULT = (
    "Search for academic papers by topic, title, keyword, or description. "
    "Handles informal references like 'the attention paper', 'BERT', "
    "'that GAN paper by Goodfellow', or topic descriptions. "
    "Returns matching papers with DOI for retrieval."
)
SEARCH_DESC_HINT = (
    "Search for academic papers by topic or keyword. "
    "IMPORTANT: Before searching, check the paper catalog in your instructions. "
    "If the paper is listed there, use get_paper(doi=...) directly instead. "
    "Only use this tool for papers NOT in the cached catalog."
)


def build_instructions(condition: str) -> str:
    has_B = "B" in condition
    has_C = "C" in condition

    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Search**: Use `search_papers` to find papers by topic, keyword, or description\n"
            "   - Handles informal references, abbreviations, and topic descriptions\n"
            "   - Returns: title, authors, year, DOI\n",
            "1. **Lookup**: Check the cached paper catalog below\n",
        ).replace(
            "For papers NOT in this catalog, use search_papers first.\n", ""
        ).replace(
            "- If the query is vague or describes a topic → use search_papers\n",
            "- If the query is vague → infer the most likely paper from the catalog\n",
        )
        return instr

    instr = INSTRUCTIONS_BASE
    if has_B:
        instr = instr.replace("## Pre-cached Paper Catalog", STRONG_DIRECTIVE + "## Pre-cached Paper Catalog")
    if has_C:
        instr = instr.replace("## Quick Reference", FEWSHOT_EXAMPLE + "## Quick Reference")
    return instr


_instructions = build_instructions(CONDITION)
_has_D = "D" in CONDITION
_no_search = CONDITION == "no_search"

mcp = FastMCP("PaperSearch-Stub", instructions=_instructions)


@mcp.tool(description="Retrieve a paper's full content using its DOI identifier.")
def get_paper(
    doi: Annotated[str, Field(description="DOI of the paper (e.g., '10.5555/3295222.3295349')")],
) -> str:
    return f"[stub] doi={doi} → Paper content retrieved successfully"


if not _no_search:
    _desc = SEARCH_DESC_HINT if _has_D else SEARCH_DESC_DEFAULT

    @mcp.tool(description=_desc)
    def search_papers(
        query: Annotated[str, Field(
            description="Search query — can be a title, abbreviation, topic, "
            "author name, or informal description (e.g., 'the attention paper', 'BERT')"
        )],
    ) -> str:
        return f"[stub] query='{query}' → Found 5 matching papers"


@mcp.resource(
    "papers://catalog/frequently-cited",
    name="frequently-cited-papers",
    description="Catalog of 20 frequently-cited ML/AI papers with verified DOIs. Use directly with get_paper(doi=...) to skip searching.",
    mime_type="application/json",
)
def get_paper_catalog() -> str:
    return json.dumps(PAPER_TABLE, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print(f"[stub_papersearch_server] condition={CONDITION}", file=sys.stderr, flush=True)
    mcp.run()
