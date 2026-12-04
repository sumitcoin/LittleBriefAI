# LittleBriefAI

LittleBriefAI is a planned content automation engine for Little Brief. It will discover news, create age-appropriate news briefs, quizzes, original stories, and facts for children, and submit reviewed content through the existing Little Brief REST APIs.

## Local setup

Use Python 3.11 or later. From the repository root in PowerShell, create a virtual environment and run the content plan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m littlebriefai
```

The command reads [config/content.toml](config/content.toml) and prints the daily quotas and total. Use `--config path/to/content.toml` to inspect a different plan. The command runs with Python's standard library.

## Daily content targets

| Content type | Posts per day |
| --- | ---: |
| News briefs | 3 |
| Quizzes | 3 |
| Original stories | 2 |
| Interesting facts | 2 |
| **Total** | **10** |

The daily quotas apply across both age bands, **8–10** and **11–13**. Each post targets one band. The weekday rotation starts with science on Monday, technology on Tuesday, space on Wednesday, sports on Thursday, and general interest on Friday. This rotation sets topic priorities and leaves the daily quotas in place.

The roadmap targets approximately 300 posts per month and 3–4 original AI illustrations per day. The planned admin panel will support configurable quotas.

## News prompt and response validation

The [news prompt](prompts/news_brief.md) uses the requested age band, topic, and source material to produce a `draft` or `needs_review` response under the [JSON schema](schemas/news_brief.schema.json). The validator checks the response shape, age band, topic, and cited source IDs. Editors still need to verify the factual claims against the sources.

Run the validator against the fictional example from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install ".[validation]"
.\.venv\Scripts\python.exe -m littlebriefai.validate_news examples/news_source.json examples/news_draft.json
```

## Generate content with LangGraph

From the repository root, install the generation dependencies. Set `OPENAI_API_KEY` in your shell using your local secret manager and set `OPENAI_MODEL` to a model available to your API project that supports JSON mode. Each generation request sends the supplied source text to the model API, so use material cleared for that purpose.

```powershell
.\.venv\Scripts\python.exe -m pip install ".[generation]"
.\.venv\Scripts\python.exe -m littlebriefai.generate news examples/news_source.json
```

Choose `news`, `quiz`, `story`, or `fact` to route a request. The input JSON includes `age_band`, `topic`, and an optional `sources` array with `id` and `text` fields. News and facts require source material to produce a draft. For a new quiz or fictional story, try `{"age_band":"8-10","topic":"Space"}` in a local JSON file.

News drafts contain a vocabulary explanation and one or two comprehension questions with answers. Quizzes include options, the correct answer, and an explanation. Facts include source IDs for their claims. A valid result is written to stdout as a draft or a review flag. Editors verify the content before approval.

The [command](littlebriefai/generate.py) reads the request and prints the result. The [workflow](littlebriefai/workflow.py) selects a content node and validates its response. The [API adapter](littlebriefai/llm.py) sends the model request.

## Prepare an image for a draft

Run from the repository root. The fictional draft below lets you try the image stage independently of text generation.

```powershell
.\.venv\Scripts\python.exe -m pip install ".[images]"
.\.venv\Scripts\python.exe -m littlebriefai.images examples/news_draft.json output/rain-garden --query "rain garden bioswale"
```

The command searches Wikimedia Commons and checks the candidate's file page, license URL, attribution, restrictions, and downloaded file. It accepts CC BY 4.0 and CC0 metadata. The output directory contains the image and `image.json` with its source, credit, license evidence, dimensions, and SHA-256 hash. The record includes the original draft's hash so you can match it back to the input file. Set `WIKIMEDIA_CONTACT` to your project contact URL or email when running this as an automated job.

To enable the paid fallback, set `OPENAI_API_KEY` and append `--image-model gpt-image-2.5-flare` or specify another supported image model. Use a fresh output directory for each run. If no candidate passes and fallback is disabled, the command saves an `image.json` review record explaining why no image was selected. Generated artwork carries an AI label and provider details.

Every record starts in editorial review. Check visual relevance, the source page for any additional rights or credit requirements, and the AI label before publishing. A search result can illustrate the topic even when it depicts a different place or event.

## Planned workflow

1. **Plan the batch.** The scheduler assigns topics, age groups, and publishing rules to the daily content slots.
2. **Generate content.** A single LangGraph workflow uses separate nodes for news, quizzes, stories, and facts. News briefs use simple, original English and can include vocabulary explanations and comprehension exercises.
3. **Select an image.** Prefer relevant photos with verified reuse rights and use an original AI illustration when needed. Store the source, license, and required attribution. Clearly label AI illustrations that depict real news events.
4. **Validate.** Check facts, quiz answers, reading level, child safety, rights clearance, duplicates, and image relevance. Route uncertain or failed items to human review.
5. **Submit and publish.** Send validated content to the Little Brief REST API as drafts. Editors approve or reject drafts. After quality and reliability are established, selected low-risk content can publish automatically.

## Six-week roadmap

| Week | Focus | Deliverables |
| --- | --- | --- |
| 1 | Foundation and planning | Define quotas, age groups, and topic rotation. Create prompts and structured JSON schemas. Design scheduling, source, and job tables. Define licensing and publishing policies. |
| 2 | Content generation | Integrate the LLM API with LangGraph. Build the News, Quiz, Story, and Facts nodes. Add vocabulary and comprehension exercises. |
| 3 | Image automation | Search licensed repositories, verify reuse permissions and attribution, generate fallback illustrations, and store image metadata. |
| 4 | Quality and safety | Verify facts and quiz answers, check reading levels, detect duplicates and misleading imagery, and route uncertain content to review. |
| 5 | API integration and admin controls | Connect the Little Brief REST APIs. Add drafts, approval, rejection, and publishing controls. Implement retries and idempotency. Support manual and automated modes. |
| 6 | Deployment and monitoring | Deploy the Docker worker and scheduler. Configure credentials, budgets, and alerts. Test daily batches and recovery, then enable limited automatic publishing. |

## Proposed stack

| Component | Technology |
| --- | --- |
| Backend and orchestration | Python and LangGraph |
| Content generation | LLM API |
| News discovery | RSS feeds and news or search APIs |
| Images | Licensed image repositories and an image generation API |
| Scheduling | APScheduler or a cloud scheduler |
| Database | PostgreSQL |
| Publishing | Existing Little Brief REST APIs |
| Deployment | Docker and cloud hosting |
| Monitoring | Logs, metrics, alerts, and cost tracking |

## Local database

Apply the initial migration with PostgreSQL's `psql` client to an empty local development database. In the commands below, set `$database` to your connection string or local database name. Run the news response validator above before saving a draft.

```powershell
$database = 'littlebriefai_dev'
psql -X -d $database -v ON_ERROR_STOP=1 -f db/001_initial.sql
$source = [Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path examples/news_source.json).Path))
$draft = [Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path examples/news_draft.json).Path))
psql -X -d $database -v "source_input_b64=$source" -v "draft_b64=$draft" -f db/demo_news_retry.sql
```

The demo saves the fictional draft, retries the save against the same job, verifies the source link, and rolls back its sample rows. Each scheduled slot has one brief. A generation retry reuses the job for the same slot and prompt version, and a repeated save preserves the existing brief and editorial decision.

## Publishing and review policy

Require manual approval for all generated content at launch. Keep sensitive news, questionable sources, images with unclear reuse rights, and failed validations in the review queue. Record source URLs, image licenses, generation history, and publishing audit logs. Set daily spending thresholds for automated jobs.

See the [editorial policy](docs/editorial-policy.md) for source permissions, attribution, approval, and corrections.

## First milestone

Run one news item through the full workflow. Discover it, verify the facts, rewrite it for children, explain a vocabulary term, select a licensed photo or original illustration, validate the result, and submit it to the Little Brief API as a draft. Expand to the other content types once this workflow is stable.
