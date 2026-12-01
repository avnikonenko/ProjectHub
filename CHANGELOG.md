# Changelog

Add user-facing changes under Unreleased. Move them into a dated version section when cutting a release.

## Unreleased

## [0.2.9] - 2026-12-01

- Connect a local Codex or Claude Code profile with `projecthub connect`. It registers ProjectHub's MCP tools and installs the ProjectHub skill.
- Use MCP to read and search saved project context, add notes and TODOs, complete TODOs, and manage Codex session links. Local MCP works without a shell network proxy.
- Clarify CLI connection errors and support an opt-in local proxy for commands run from sandboxed shells.
- Download Scheme diagrams as PNG or JPEG.

- Clarify software responsibilities in Scheme Architecture and show evidence-backed decisions, validation, and handoffs in Workflow and Focused Scheme.
- Prioritize named Python functions and include relevant SQL search evidence in Focused Scheme.

## [0.2.8] - 2026-11-25

- Keep saved dependency purpose explanations visible in Scheme for matching declarations from the same repository.
- Show source citations directly for dependencies without a supported purpose explanation.
- Ask the selected AI provider for short package-role explanations when Scheme has a dependency declaration but no supported explanation of project use.
- Group repeated Scheme dependency declarations by package and ecosystem, with expandable exact constraints and citations.

## [0.2.7] - 2026-11-24

- Continue Q&A generation after a small, validated draft overflow and reuse completed draft batches on retry.

## [0.2.6] - 2026-11-24

- Ask about a saved General or Focused Scheme, including earlier General Scheme versions, with answers linked to supporting evidence.
- Find relevant passages within long saved Scheme excerpts and record when the question context includes only part of a source.
- Set separate node and edge limits for General and Focused Scheme. Set edges to zero for a nodes-only diagram.
- Auto generation workers adjust to demand, provider rate limits, and local memory pressure. Fixed worker counts remain available.
- Set one reported-token limit for a Generate action, including parallel jobs and a Scheme queued after Knowledge. The combined counter resumes after a project switch or same-tab reload.
- Keep rejected or busy generation requests from using up the shared token-action registry.

## [0.2.5] - 2026-11-23

- Link local Codex and Claude Code sessions from Sources. Preview the conversation before linking, and refresh saved Claude Code transcripts as work continues.
- Keep Claude Code history across compaction and reuse matching imports when linking. Newly linked sessions appear in the list immediately.
- Recover missing original citations when Scheme cites published Knowledge, with one retry if the citations exceed the per-claim limit.
- Improve general Scheme coverage of application entry points, code handoffs, and configuration choices within the same overall evidence budget.
- Preserve evidence for full-text indexing and search handoffs in general Scheme.
- Improve Focused Scheme evidence for named source files, configuration defaults, and active entrypoint calls.
- Check selected Focused Scheme handoffs against the actual code endpoints, relationship, and condition.
- Improve General Scheme evidence for major workflow alternatives and validation-to-save paths. Collapse identical diagram edges.
- Check project ownership before previewing Codex sessions and reject conflicting Claude conversation identities before replacing an import.
- Include active generation revisions in both export formats and add a readable Focused Scheme to ZIP exports.
- Keep validated diagrams when optional Scheme checks fail, and improve recovery from malformed generation responses.
- Reveal newly started sessions in Sources and let saved Scheme versions open even if the current inspection fails to load.
- Keep deleted conversation, source-copy, TODO, saved response, and saved version IDs retired. Older links whose identity cannot be confirmed show an unavailable source.
- Allow separate project data directories to initialize concurrently in one process.

- Import public ChatGPT and Claude chats, JSON exports, and structured Markdown from Sources. Preview imports, manage saved conversations, and keep original source copies in project exports.
- Generate with a signed-in Claude Code or Codex account. Check either provider in Settings and select the active project's AI profile.
- Resume generation with valid cached batches, save progress across restarts, and retry results with recoverable gaps. Summary-assisted review builds and reuses conversation overviews.
- See provider-reported token usage during generation, with the number of requests that supplied a total.
- Download a project archive with readable Markdown, Mermaid diagrams, structured JSON, and saved source files.
- Make a previous generated result active again from its version history.
- Preserve older Knowledge summaries when deleting an Overview, and keep Q&A actions tied to the selected version.
- Collapse IDE context in saved Codex history so conversation messages are easier to scan.
- Keep regular documents separate from conversation updates and reject invalid transcript text before saving.

## [0.2.4] - 2026-11-19

- Choose Balanced, Code first, or Sessions first from Scheme or Generation. Queued runs keep the requested focus, and saved Schemes and attempt settings show it.
- Clarify dependency purposes and declaration evidence in Scheme.
- Retry Knowledge extraction when an item has no original citation, and preserve supported items if the retry still lacks evidence.
- Explain review depth, Scheme focus, and how to install the latest code from Git.

## [0.2.3] - 2026-11-19

- Improve large-project reviews with wider conversation coverage and reusable summaries.
- Prioritize documented Python entry points and their local modules in Overview code evidence.
- Search original indexed conversations from Knowledge.
- Show per-attempt generation settings and improve recovery from malformed model output.
- Identify linked Codex sessions with missing history and explain how to unlink them.
- Expand the Scheme dependency inventory and refresh the user guides.

## [0.2.2] - 2026-11-18

### Added

- Remove a project after confirmation. ProjectHub removes its saved data and
  reserves the old project ID. Registered repository files and original Codex
  history stay in place.

### Changed

- Move the version into the top bar and keep controls visible at larger text sizes.
- Lead the quick start with the downloadable wheel and show where to read saved
  results. Update the API reference, generation retry guidance, and Scheme docs.

### Fixed

- Preserve managed uploads inside registered Git repositories during project
  removal and during cleanup after restart.
- Make tag progress polling tests deterministic.

## [0.2.1] - 2026-11-18

First public release. Includes the earlier 0.2.1 development build below.

### Added

- Optional wheel installation with pipx or pip in a virtual environment. The wheel includes the built interface, database migrations, CLI commands and optional Codex skill installer. The source installer remains available.

- Advanced Scheme settings for the local file read limit and final evidence package limit. Saved Coverage records the values used for each result.

- Scheme excerpt budget in Settings with 40,000, 60,000, and 80,000 character presets. Coverage points to this setting when the excerpt cap leaves out files.

- List skipped Scheme files with their individual omission reasons in coverage details.

- Persistent generation results distinguish failed, timed-out, cancelled, interrupted and dependency-skipped attempts from earlier saved output. Checkboxes and Regenerate selected let users choose individual views; Retry unfinished runs only unsuccessful or missing views, reusing caches and preserving Knowledge-before-Scheme ordering. Abandoned work is marked Interrupted after restart. Reloading while Scheme waits for Knowledge continues tracking the queued job and reloads its saved result on completion.

- Regenerate all runs idle Overview, Knowledge, Q&A and Implementation Choices jobs concurrently, then starts Scheme after Knowledge is successfully saved. Each project/view keeps its own progress, cancellation, cache and saving; duplicate jobs are blocked. Settings describes the worker count per job, while restart and source/account maintenance remain exclusive.

- Terminal-agent commands to unlink exact sessions or move external session associations between projects, preserving Codex identity and indexed history with project ownership checks and audited transfers.

- Parameters & Trade-offs under Knowledge: independently generate searchable code/configuration defaults, conditional values and project-specific explanations with original file/line evidence. Keep inferred explanations distinct, exclude run tracking and generic caveats, and preserve saved results and revision history.

- Scheme can use bounded published Knowledge with original evidence, preserving design status separately from implementation. Record the Knowledge publication and selection counts in saved Scheme details, include publication changes in freshness, and keep unpublished previews separate. No extra model calls or automatic generation.

- Collapsed Coverage & technical details for Overview, Knowledge, Q&A and Scheme, with saved-run counts, timing, cache reuse and available inspection limits. New results retain measurements through reloads and revision history; older results show missing measurements without borrowing current data.

- Save Scheme file inventory, read/prefix/failure counts, exclusions and final AI evidence counts with each generation. Show inspection rules and trade-offs in collapsed Code structure details, with timing diagnostics in Scheme details and clear separation of saved, current and legacy coverage.

- Restart ProjectHub from Settings when using the managed launcher. Block restart during active work, reconnect to the new server instance, and offer an optional page reload while preserving unfinished browser edits.

- Searchable Knowledge scopes under More filters: type a partial name to match related scopes or choose an existing scope suggestion.

- Optional Codex notes-skill installation during setup, with a standalone installer, checkout-linked updates, and protection for existing skills.

- Terminal TODO creation accepts related Markdown notes; the agent skill uses short titles with details stored on the same task.

- Scheme colors distinguish entry blocks, intermediate components, and outputs in both themes, including saved diagrams without regeneration.

- AI-generated, project-specific tags for Knowledge and AI Q&A. Browse all tags or type to filter alongside existing controls; retain overlapping memberships, original records and citations, with incremental assignment reuse and project-scoped caches.

### Changed

- Use the Generation results panel to generate or refresh Overview, Knowledge, Scheme, Q&A and Implementation Choices & Limits in one place.

- Knowledge generation always validates and saves its summary and records automatically, including legacy generation aliases, with no manual publication controls. Previous results survive failures and cancellations; older stored results remain read-only history with their availability shown separately from current Knowledge. Scheme follow-up is server-owned and is skipped if Knowledge fails.

- Refocus Parameters & Trade-offs as Implementation Choices & Limits: surface code-backed caps, filters, fallbacks and unsupported paths with separate definition and usage locations. Keep ordinary defaults and older saved results available; code links open saved evidence without losing project navigation.

- Show conversation evidence before targeted code inspection, clarify supporting code's role, and collapse repeated scope notes while preserving exact measurements.

- Lead Coverage & technical details with saved evidence coverage: eligible files versus supplied excerpts, per-file read extent, omissions, and conversation input against all linked sessions and imported shared chats. Keep request/worker/cache counts in secondary diagnostics, preserve unknown legacy totals, and use grey technical headings.

- Separate the general Project Overview from the detailed Knowledge Summary. Save each independently, label unpublished previews explicitly, preserve original evidence and revisions, and keep Overview refresh separate from Knowledge generation. Recover older matching detailed summaries without rewriting the general view.

- Preserve source-supported parameter defaults, reported overrides, scope and concrete project-specific trade-offs in generated Knowledge; exclude generic method caveats and distinguish reported settings from verified runtime values.

- Collapse conversation index status and manual refresh into Source details in History. Automatic sync continues, with a compact attention indicator when a sync or refresh fails.

- Keep Scheme diagrams focused on project capabilities rather than CLI wrappers and storage details. Read feature guides and preserve their original purpose, prioritize current application evidence over backups, and include source-linked Conda/pip environment dependencies with CPU/GPU constraints. Separate CI, build and documentation requirements from runtime declarations.

- Replace Scheme's 24-file inspection cap with bounded bytes and time. Keep entrypoint priorities, separate the directory-display limit from inspection, report budget omissions, and prevent oversized evidence packages.

- Use 10 parallel AI workers by default, based on controlled timing and memory measurements. Existing explicit settings remain supported.

### Fixed

- Prevent direct server startup from interrupting jobs owned by another ProjectHub process using the same data directory.
- Preserve credential-free Git protocol remotes and escaped repository paths while redacting authentication details.
- Preserve terminal Review errors when acknowledgements fail, and report a dropped connection during resume as interrupted.
- Reject release builds that are missing lazy frontend chunks or their assets.
- Save AI model and reasoning choices for the selected project and account. Switching accounts clears the previous choices even if you leave the project while saving.

- Keep generation summaries consistent during concurrent saves, include older Knowledge in unfinished retries, retain open history after a new result saves, and avoid reporting failure after a successful save when transport cleanup fails.

- Inset the generation-results panel and group dates beneath statuses for clearer row separation at larger text sizes and in narrow panels.

- Keep mobile project names separate from pin icons and wrap long AI-result action buttons within narrow panels.

- Parameter inspection now filters credential accessors, sensitive match patterns and credential comment continuations, and preserves exception/loop/match/context-manager conditions. Returning from parameter history rechecks source freshness instead of reusing an old verdict.

- Mark turn-limited conversations as partial even after empty turns, reject files changed during inspection, bound category coverage by repository totals, and keep read paths visible when per-file details are missing.

- Preserve legacy Knowledge Summaries before refreshing their general Overview or deleting a backing Overview revision. Recover read-only generation status after an interrupted Overview response, and keep Knowledge progress visible when switching to Overview.

- Preserve complete source evidence for long Scheme dependency manifests using bounded declaration chunks. Follow explicit imports into safe archive paths without promoting unreferenced backups, redact pip references with extras, retain compatible-release constraints, and keep distinct dependency versions independently identified while removing exact duplicates.

- Keep dependency-table headings on one line at larger text sizes, with horizontal scrolling on narrow screens.

- Report unavailable home directories as configuration errors and preserve the actual settings error in terminal commands instead of blaming the local port.

- Keep a selected historical Scheme visible across tab returns and ignore stale profile reads after the project account changes.

- Reject Codex notifications that explicitly name another session's thread. Enforce embedded project identities in agent Knowledge/Scheme reads, preserve text containing NUL characters across paging, and report unresolved repository home paths as validation errors.

- Preserve major application workflows in Scheme evidence by prioritizing literal Python CLI entrypoints and README feature sections. Reserve space for repository evidence alongside discussions, retain bounded inspection, and refresh older inspection caches.

- Preserve Overview synthesis worker counts and timings in the interface and preview exports. Reset stale extraction progress during synthesis, track active batch times, and report follow-up tagging workers and timings accurately.

- Run independent staged Overview summaries and follow-up AI tag assignments in parallel within the configured worker limit. Preserve sequential dependent stages, stable source ordering, cancellation and validated caches; record per-batch synthesis timings.

- Normalize repeated valid Scheme citations and identify the exact citation field when reference types, counts or IDs are invalid. Continue rejecting unknown and cross-project references and preserving the last saved Scheme on failure.

- Knowledge generation makes one shared correction attempt for unsupported agreement or invalid quotations, then fully revalidates the result. Unsupported decisions remain rejected; source ownership errors do not trigger a retry, and failed output never replaces saved results.

- Quote-selection retries use one source-owned selector instead of independently choosing source and quote IDs. Restore exact source identity and text before validation; reject redundant identity fields.

- Knowledge extraction no longer fails an entire generation when an item cites only neighboring context. Fully validated overlap-only candidates are excluded from that batch; primary evidence, quotation and agreement checks remain enforced.

- Generate independent AI Q&A drafts and consolidation groups using the saved parallel worker setting, with phase-specific progress and timings, deterministic ordering, and reusable completed caches. Retry an explicit JSON whitespace-formatting failure once on a fresh transport through the existing structural-schema adapter, preserving local output limits and citation validation without retrying unrelated generation errors.

- Keep delayed AI Q&A reloads from replacing a selected historical version or newer changes. Bind cached Q&A drafts to the original evidence content and revision, while retaining cache reuse for unchanged evidence.

- Give note-edit requests and forms workspace identities so delayed responses cannot replace another editor, discard unsaved values, or change its save target. Cancel pending edits on navigation and pagination.
- Preserve literal special characters in SQLite data paths; serialize duplicate shared-chat import checks and accepted-decision task creation with their writes.
- Verify inherited connector isolation before every AI generation, including pooled and parallel requests, without editing Codex account configuration.
- Synchronize cleanup regression tests on completed writes, distinguishing sent requests with uncertain delivery from requests closed before sending.

- Close Codex processes and pipes on malformed output or unexpected EOF, including invalid RPC error envelopes, and report uncertain delivery explicitly.
- Enforce history-cache budgets while reading and recheck index revisions before caching, preventing concurrent refreshes from bypassing limits.
- Apply the same UTF-8 byte limit to expanded shared-chat imports and note editing. Preserve oversized existing transcripts through metadata-only edits without resubmitting or truncating unchanged text.

- Bound Codex transport writes by request deadlines and cancellation, release clients when sessions are unlinked, and retire obsolete or oversized duplicate-history caches.
- Mount expanded Knowledge content on demand, paginate related records, share published snapshots, and stop redundant idle or hidden tag polling.
- Read revision metadata without historical snapshot bodies, accelerate Knowledge source-label search, and allow exact full-content edits of large imported notes.
- Include saved AI results and provenance in project JSON exports, spool exports and audit history to disk, support audit pagination, and bound repository status output and deterministic summary reads.

- Keep all saved review responses reachable through independent paging, even after long raw-event histories; serialize and abort browser polling so older requests cannot overwrite newer results.
- Mark review requests failed on terminal Codex errors instead of leaving them stuck as sent, while retaining matching later completion evidence and protecting newer running turns from delayed older completions.

- Load note and imported ChatGPT transcript content on demand instead of including it in every project load. Exclude duplicate audit bodies from the lightweight response, preserve source links and full-content editing, and retain existing export and API defaults.

- Distinguish conditionally equivalent implementation optimizations from unresolved policy choices in Overview synthesis, without upgrading acceptance or claiming independent validation. Preserve Knowledge records and reusable source-stage caches.

- Recheck previously untagged records when the available topic catalog changes, while preserving existing positive assignments and zero-call reuse when unchanged.
- Clear transient AI-tag progress errors when polling recovers without hiding actual generation failures. Reject malformed saved tag records explicitly before sizing input.

- Use shared-topic compact classification by default for large AI tag jobs, with shorter tag-only context and packed numeric output. Keep small results to one call, preserve reasoning settings and existing worker counts, and retain the legacy strategy through `PROJECTHUB_COMPACT_TAGS=0`.

- Review newly untagged records once in experimental compact tagging, extend the shared catalog with missing subjects, and reassign only those records. Preserve existing assignments and cache review results; unchanged repeated runs make no new model calls.

- Generate AI tags only through a separate explicit button for saved Knowledge and Q&A. Give tagging its own batch progress, cancellation and time budget; main results no longer wait for tag generation.

- Separate the per-reply tag limit from the combined project catalog limit so valid independent batches can exceed 40 topics without failing on every cached retry. Retire unused topics and bound the complete tagging prompt.
- Dismiss the tag dropdown after selection, on Escape and on outside clicks. Explain and disable tag filtering while Q&A shows a selected project-search result.
- Report malformed saved Knowledge item identities explicitly before validating tag memberships, avoiding unhandled preview errors.

- Preserve configuration, phase and population scopes when combining Overview stages, instead of inventing policy conflicts from different explicitly defined rules. Keep original source stages and normal-sized synthesis unchanged.
- Declare the existing 100-character diagram-label limit in the AI response schema, matching validation so valid generation does not fail on an undeclared label constraint.
- Retry a fresh quotation-copy failure once using source-owned snippet IDs, restoring exact original text before strict validation. Reuse canonical caches, retain the quotation limits, count the additional request, and avoid retries for foreign sources, incorrect speakers, transport failures or invalid cached data.
- Show separate counts for changed tracked files and untracked files in the repository overview.

- Report oversized evidence quotations with their actual character count and the 1,600-character limit, instead of incorrectly suggesting a speaker/source mismatch. Keep strict quotation validation and existing limits unchanged.
- Preserve material eligibility, state guards and explicitly named outcome subsets in each extracted Knowledge statement. Keep retained-charge rules separate from permission to release capacity, and version the extraction instructions so older cached overgeneralizations are not reused as corrected results.
- Keep later same-turn completion reports with selected earlier requests in oversized Overviews, so reported completed work is not presented as still pending. Budget exact context excerpts with their Knowledge records and reject stale or unavailable supporting evidence.
- Keep overflow-specific Overview instructions out of normal synthesis prompts; restore the pre-fallback instructions for both small and fully compacted inputs.
- Preserve normal Overview generation and automatically select whole evidence-backed records only when its input exceeds the limit. Improve accepted-decision coverage, remove alphabetical scope bias, and strengthen clause-specific citation instructions for the fallback.
- Fit large Knowledge-generated Overviews through a disclosed, balanced selection of complete evidence-backed records. Keep the full Knowledge snapshot intact, preserve conflict groups and original quotations, and enforce the actual compacted input limit before generation.
- Explain oversized Knowledge overview inputs with the actual compacted character count, limit, overage and included item/code counts; distinguish size limits from timeouts and name the preserved saved results.
- Apply the shared parallel AI worker setting to legacy Project status and AI Q&A history processing and independent evidence-reduction groups. Capture settings per job, preserve source order and existing caches, retain completed work on failure, and avoid unnecessary reduction calls when the tail already fits.
- Preserve complete Scheme workflow passages and diagrams instead of cutting notes at a fixed prefix. Retrieve relevant later sections with exact spans and speaker context, keep fenced diagrams intact, and deduplicate shared turns before applying the existing evidence budget. Distinguish proposed sequence from unknown validation criteria or implementation.
- Match thread-count and generation-profile help text to the other Settings explanations, using the same font size and theme colour.
- Make Knowledge reload explicit: reread saved published results and the saved preview, show loading/success/error feedback, and open the saved preview when no published snapshot exists. Preserve saved results on read failures and keep reload separate from generation/publication.
- Clear heading-specific context warnings when fresh extraction supplies the missing continuation, while preserving independent conflicts. Keep incomplete-heading warnings when the continuation exceeds the bounded context size.
- Reopen and focus a knowledge record on every relationship-link selection, including an already-selected record that was manually collapsed.
- Preserve the qualifying continuation when an extraction window ends at an assistant heading. Reuse unaffected caches; flag older heading-only interpretations for context review without rewriting their status or evidence.
- Keep knowledge briefs focused on project meaning instead of repeating citation-processing details.
- Reduce repeated preference cards through expandable interpretations from the same user passage, preserving every record, filter result and direct link.
- Preserve independent tentative proposals and clearly requested preferences during extraction. Treat tool tables repeated as question context conservatively rather than adopting every listed backend; version the extraction instructions and use smaller context-preserving windows.
- Generate briefs around project workflow, integrity/retention policies and reasons, keeping design agreement separate from implementation evidence and avoiding repeated evidence-label prefixes.
- Keep lossless compaction at 180,000 characters and bound synthesis to 240,000 so the evaluated detailed knowledge fits without dropping records. Cached extraction remains reusable.
- Fit larger knowledge previews using explicit defaults for repeated item fields in the synthesis request. Preserve every record, status, rationale and quotation, with the synthesis size limit unchanged.
- Explain malformed knowledge-extraction responses precisely, including the returned item count when it exceeds the bound, while preserving successful batch caches and withholding source content from errors.
- Keep words intact in Markdown table cells so short headers such as Priority do not split across lines; wide tables scroll locally.
- Restore named imported ChatGPT conversations in Sources with paged links to saved transcripts and original shared chats.
- Count successfully cached extraction batches in failed-run progress even when a sibling fails before the coordinator records their completion. Preserve the original failure and stop further dispatch.
- Require source support for extracted reasons and limitations as well as statements. Knowledge briefs cross-check original excerpts instead of repeating unsupported caveats or interpreting recommendations and missing metadata as proof that work or version pinning is absent.
- Preserve configurable policies and concrete inspection properties in knowledge statements. After real comparisons exposed mixed-status compression at 24 records, increase the bounded extraction ceiling to 36 and version the instructions/schema; retain earlier caches without reusing obsolete interpretations.
- Evaluation distinguishes statement-level knowledge, structured details and quotation-only retention, without treating regex matches as semantic-accuracy scores.

### Added

- A collapsible Not planned TODO category with an icon to mark items or return them to open work; items remain saved and searchable.

- Automatic staged synthesis for large Knowledge overviews: process every eligible input in bounded requests, preserve original-evidence citations, cache validated stages for retry, and report stage progress without publishing partial replacements.
- An editable Overall time budget in Settings (30–7200 seconds, default 900), saved locally and applied to the next generation without changing active requests.
- Activate a reviewed saved Knowledge result with **Use this result**, updating its matching Overview atomically without another AI call. Reject changed sources, repository evidence or Overview baselines and preserve existing results on failure.
- Add persistent Quality, Balanced and Economy profiles for opt-in knowledge generation. Keep Quality and its matching caches unchanged; mark alternate profiles experimental, preserve explicit model/effort choices, and disclose Economy's bounded partial coverage.
- Show per-run profile, duration, requests, extraction-cache reuse, coverage and actual Codex-reported tokens in expandable preview details and JSON exports. Missing usage remains unavailable; repeated events are deduplicated and partial reports are labelled.
- Recover successful unpublished knowledge previews after refresh/restart through project-scoped revision storage. Restore active progress, preserve the previous preview after failure, and download its complete JSON without invoking AI or publishing it.
- Long notes show compact Markdown previews with Expand/Show less; searching reveals full matching notes.

- Search all Notes and TODOs before pagination, including completed TODOs, with match counts and local filtering.

- Agents can cross out existing TODOs through the ProjectHub skill using `projecthub todo complete` without deleting notes or pins.

- Main Settings includes a persistent Parallel extraction workers control (1–4), with loading/saving feedback and failed-save recovery. Changes apply to the next generation without restarting or interrupting an active run. Saving preserves unrelated ProjectHub settings and does not invoke Codex.

### Changed

- Tighten page/control spacing, keep prose at a comfortable reading width while tables and diagrams use more space, and standardize saving/progress/error/cancellation feedback near the related actions.
- Make list action icons quieter at rest, with consistent square targets and matching hover/keyboard-focus highlights. Pinned TODOs stay prominent; touch targets remain larger.
- Merge colour-palette and text-size help into one About appearance section in Settings.
- Show saved Knowledge results directly with Generate/Regenerate actions. Remove manual reload controls and preview-only explanatory panels; refresh saved data on returning to the page and refresh Overview after activation.
- Put main and project AI settings explanations in collapsed, keyboard-accessible help sections. Keep controls, save feedback, errors and active override notices visible.
- Separate current usage/configuration guides from historical experiment methods and results in `docs/experiments/`; preserve reports and link both collections from the README.
- Make parallel AI reading threads an editable count in Settings instead of a 1–4 dropdown. Keep the default at 4, limit actual concurrency to available batches, and document resource/usage risks.
- Use compact, left-aligned empty messages; omit the empty shared-conversation card in Sources and show a short inline message in History, preserving import actions and saved lists.
- Use one project-wide search at the top, with paged result-type filters for TODOs, notes, conversations, Q&A, knowledge and sessions. Remove duplicate search fields from individual tabs; search reads saved data without invoking AI.
- Standardize Overview, AI Q&A and Scheme result headers with saved time, available freshness information and one generation action; keep secondary Q&A and Scheme controls in expandable details.
- Multiple citations collapse into an expandable source count; each supporting source remains linked to its full evidence.

- Sources leads with compact ChatGPT/session add controls and the session list; connection diagnostics are expandable below, with all existing actions retained.

- Run opt-in knowledge extraction with four independent Codex workers by default (configurable from 1–4), preserving batch context, cache identity and reconciliation order. Keep completed caches on failure and stop sibling requests cooperatively; `PROJECTHUB_EXTRACTION_WORKERS=1` restores serial extraction. Record ordered batch timings in generation diagnostics.

- Persist extraction concurrency in ProjectHub's `[ai] extraction_workers` setting, with an environment override and a default of four workers. Existing saved preferences remain unchanged.

### Fixed

- Keep knowledge extraction's numeric output bounds in its prompt and local validator while constraining JSON structure and source IDs on the server, following an isolated successful probe of a repeatedly stalled dense batch. Resolve unique whitespace-only quotation selectors to exact original source spans; reject changed content, ambiguous matches and wrong speakers.

- Fit larger knowledge briefs through lossless evidence dictionaries, explicit repeated-metadata defaults and temporary citation aliases. Restore original IDs before resolving citations, preserve proposal–acceptance evidence, and keep the synthesis limit unchanged. Cache corrected source spans as literal original text for rollback compatibility.

### Fixed

- Reject metal-coordinating-water false positives in the configurable crystallographic-water recall screen. Stop excessive streamed JSON-formatting whitespace with an explicit generation failure while preserving saved results; never accept a partial response.

### Changed

- Compact extraction payload JSON without changing its parsed content or cache identity; measured payload reduction is 0.6%, not an established latency improvement.

### Fixed

- Compact knowledge-brief synthesis JSON and omit only empty optional presentation fields so the evaluated 167-record snapshot fits the existing input limit without discarding knowledge or quotations.

### Changed

- Compact knowledge extraction quotes and explanations while preserving acceptance context and independent claims. Balance coverage across primary messages; raise the bounded per-batch item ceiling to 24 after isolated tests showed important later constraints were omitted at 16. Version instructions/schema to invalidate old extraction caches safely.

### Fixed

- Align the knowledge-extraction response guard with schema bounds instead of rejecting valid large responses as invalid JSON. Deduplicate exact evidence references after validating every reference; distinct quotations and source identities remain preserved.

### Fixed

- Knowledge previews now expose shared batch progress, time budgets and cancellation controls. Cancellation responses no longer share mutable timing data with internal progress state.

### Changed

- Stop legacy evidence reduction as soon as the full remaining input fits, avoiding unnecessary model calls and preserving untouched evidence. Record stage durations in generation status/server logs and expose knowledge-extraction batch timing and cache reuse.

### Added

- GitHub-flavoured Markdown rendering for tables, task lists, and strikethrough, with palette-aware table styling.

- History batch totals, per-batch timing and cache reuse in AI generation progress; cooperative cancellation and a configurable overall generation budget preserve previous saved results and completed caches.

### Earlier 0.2.1 development build (2026-11-10)

#### Added

- Project Knowledge tab with local search and filters, expandable reasoning and original evidence, source availability, conflicts and supersession. Matching knowledge-generated overviews link to compact important choices; unpublished previews stay separate and opt-in. Dashboard is labelled Overview; Scheme remains separate.

#### Changed

- Notes use document-style Markdown typography with distinct headings, readable spacing, and contained code blocks.

- The ProjectHub agent skill submits UTF-8 Markdown note files and avoids wrapping whole notes in code fences, so saved notes render as formatted text.

- Version opt-in knowledge extraction instructions to preserve independently proposed options, concrete scientific checks and clear user selections. Source-pinned recall regressions supplement the existing agreement and cache tests; live quality evaluation remains separate from software checks.

#### Fixed

- Missing publication identifiers no longer count as a matching brief/knowledge pair.

- Knowledge citation selection follows recorded proposal–acceptance chronology and preserves ambiguous pairs. Speaker/order corrections invalidate current evidence support without rewriting historical agreement. Shared synthesis quotations are sent once to avoid unnecessary input-limit failures.

- Opt-in knowledge briefs include original acceptance excerpts during synthesis and retain proposal–acceptance citation pairs when shortening visible references. Underlying knowledge and evidence are preserved.

## [0.2.0] - 2026-11-09

### Added

- Display the application version at the bottom of the sidebar; API and Codex client metadata use the same release version.

- Delete individual saved AI Q&A entries, review responses, and older overview revisions.
- Add multiple TODOs together, edit their notes, and delete individual TODOs.
- Knowledge-pilot previews can be evaluated without publishing. Successful extraction batches remain cached if later synthesis fails; publishing saves the knowledge snapshot and brief together.

- Opt-in evidence-based knowledge pilot with source-checked reference cases, contextual extraction caches, conservative history reconciliation, and atomic knowledge/brief publication. Existing brief generation remains the default pending evaluation.

- Exact shared prefixes in forked Codex histories can be collapsed while preserving original messages and alternate-session source links.

- Scheme diagrams support zoom, fit-to-view, and fullscreen without another AI request.

- Terminal agents can link their current Codex session to a project using the existing ProjectHub skill and `projecthub session link`.

- Scheme tab with source-backed architecture/workflow diagrams, direct dependencies and code structure, saved revisions, and separate freshness/coverage indicators. Explicit generation uses existing project AI settings.

- Black palette with neutral light surfaces and a charcoal (#171717) background in dark mode.

- Choose Green, Lavender, Warm sand, or Slate blue in app settings; the saved palette works with light and dark mode.

- Star TODOs to pin them first in their open or completed list, across pages and reloads.

- App settings now offer persistent text sizes from 100% to 200%, including labels and controls.

- Add a named Codex profile by directory in AI settings; duplicate directories are hidden.

- Preview open issues from a public GitHub repository on the Dashboard.

- Edit AI response instructions per project from AI settings.

- Dashboard Project status now summarizes current work, blockers, and next steps, with expandable details, evidence labels, and numbered citations.

- Local project-evidence snapshots and brief freshness checks, without automatic AI requests.
- Successful brief revisions now retain an evidence baseline; unreadable repository evidence is marked unknown rather than current.

- Delete notes from the Notes tab without deleting original files or conversations.
- Unlink Codex sessions from Sources without deleting their original threads or saved ProjectHub records.

- Save selected passages from conversation history as notes, with an optional comment and a link to the source.
- Ask Project in Reviews answers from saved project evidence and links to its sources.
- The dashboard shows the branch, three recent commits, and working-tree status for linked Git repositories.
- Linked Codex history syncs in the background. Individual sources can be paused without losing saved history.

### Changed

- AI Q&A focuses on conversations and terminal Codex sessions rather than treating backlog items as project knowledge.
- Settings panels close when clicking outside. Shared AI writing recommendations favor concise, complete answers while allowing context needed to understand them.
- Knowledge extraction retains proposal–acceptance context, separates tentative clauses from accepted commitments, and keeps historical agreement separate from current source availability.

- Knowledge-pilot briefs suppress presentation repetition without merging source knowledge, preserve distinct scopes, and distinguish missing acceptance evidence from nonacceptance.

- Overview, Q&A, Ask Project, and Scheme evidence avoid repeated copies of confirmed shared conversation prefixes. Detection is project-scoped and does not rewrite Codex history or existing reports.

- Compact project headers and consistent TODO, note, and session rows; full thread IDs remain expandable and copyable. Summary metadata, sources, and previous versions are grouped outside the main answer.

- Scheme prioritizes production/import-linked code, preserves useful declarations and static call names, and describes the main project workflow instead of its own generation pipeline.

- Linking sessions uses the Codex name or preview when available, with an optional custom name. Linked history turns show their session name alongside the ID.

- TODO titles use the full reading font size and grow with the accessibility text-size setting.

- Q&A retries reuse successful project-scoped drafts, and larger bounded evidence batches reduce sequential Codex calls.

- AI Q&A merges overlapping questions across conversations and ranks entries by lasting usefulness. The default limit is 25, and you can choose a different limit before refreshing. Citations are numbered from the displayed sources.

- Project overviews use two complete sentences, a single Current work section, and next steps based on explicit priorities rather than repeated AI suggestions.

- Project status leads with a concrete overview and reconstructs reported architecture from bounded repository excerpts and sessions. Recent original discussion can correct older compressed summaries; generic validation gaps are no longer duplicated.

- Register Codex profiles from app-wide Settings; project AI settings retain only profile selection.

- Load project workspaces only when opened, and cancel browser requests for history pages when leaving the view.

- Latest activity includes the linked repository’s three most recent Git commits in date order with project activity.

- AI generation shows plain-language stages and elapsed time across project tabs.

- Renamed the dashboard’s main summary to Project status; Dashboard remains the page name.

- Sources shows session names, IDs, and Codex activity timestamps when available. Edit a session to assign a topic, then organize Sources by topic or recent activity.

- Sources supports renaming, searching, and filtering sessions, with the most recent local activity shown first.
- Reviews keeps continuing Codex discussions collapsed by default. New review sessions take their names from the first question.
- The stacked-layers logo appears in the README, with a transparent icon in the browser tab and sidebar.
- Removed structured decision acceptance prompts from the interface while preserving historical records and audit history.

### Fixed

- Invalid Q&A citations receive one bounded retry; citations are checked against the evidence supplied to that batch.

- Shared-history groups preserve message order, complementary excerpts remain in AI evidence, unreadable or known-stale indexes do not cause unsafe collapse, and alternate-session metadata no longer invalidates unchanged reduction caches.

- Since your last update describes evidenced project changes directly instead of narrating discussion about the summary.

- History summaries constrain citations to their input batch. Selected-profile history reads reuse one reader per session, avoiding a Codex process restart for every page.

- Recover ongoing AI generation progress and results after a browser refresh, with the original elapsed time.

- Project status and AI Q&A progress stay visible when switching tabs in the same project.
- Brief generation reports supported Codex failure reasons and ignores completion events from other turns.

- Older project summaries show their overview first, and sources for discarded validation entries are no longer saved.

- Project status freshness now detects Git staging and edits to historical accepted decisions. Deleted files no longer make freshness permanently unknown.
- Editing project details or the linked repository rechecks dashboard freshness.
- Project goals and description now reach the project-status generator instead of being omitted from its evidence.

### Maintenance

- Added reference cases and live knowledge-pilot evaluations for incremental updates and cache reuse. Formal human verification remains pending; the pilot stays opt-in.
- Preserved existing project briefs through the additive knowledge-storage migration.
- Publication setup includes an MIT license, a shorter illustrated README, installation tooling, and editable private configuration using existing Codex sign-in profiles.

- Reuse one request-scoped Codex transport across overview and Q&A batches while keeping each call in an isolated ephemeral thread.
- Small note edits preserve cached summaries of unchanged chunks and refresh their citation metadata.

- Reuse per-session indexed conversation text after checking its freshness, avoiding repeated history-page reads during AI generation.

- Extracted brief rendering and source-reference components while preserving the existing dashboard and revision history.

- Split self-contained frontend components out of the main application file without changing user-facing behavior.
