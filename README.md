# LittleBriefAI

LittleBriefAI is a planned content automation engine for Little Brief. It will discover news, create age-appropriate news briefs, quizzes, original stories, and facts for children, and submit reviewed content through the existing Little Brief REST APIs.

## Daily content targets

| Content type | Posts per day |
| --- | ---: |
| News briefs | 3 |
| Quizzes | 3 |
| Original stories | 2 |
| Interesting facts | 2 |
| **Total** | **10** |

The roadmap targets approximately 300 posts per month and 3–4 original AI illustrations per day. Topics rotate across sports, science, technology, AI, space, and other child-appropriate subjects. The planned admin panel will support configurable quotas. Age groups and the rotation schedule will be defined in Week 1.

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

## Publishing and review policy

Require manual approval for all generated content at launch. Keep sensitive news, questionable sources, images with unclear reuse rights, and failed validations in the review queue. Record source URLs, image licenses, generation history, and publishing audit logs. Set daily spending thresholds for automated jobs.

## First milestone

Run one news item through the full workflow. Discover it, verify the facts, rewrite it for children, explain a vocabulary term, select a licensed photo or original illustration, validate the result, and submit it to the Little Brief API as a draft. Expand to the other content types once this workflow is stable.
