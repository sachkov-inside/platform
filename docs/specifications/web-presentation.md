# Web presentation

Accepted owner decisions on Reader controls, the course frame, mobile control density and site
animation in `apps/web`. Standards review checks UI changes against this specification; the owning
issues and evidence keep the history.

## Site animation

- Build site animation as a page-local CSS component using platform tokens and `lucide-react`.
  The static cover stops the same component's loop. Support `prefers-reduced-motion`; change scenes
  without morphing objects. Embedded video is not a site asset. Owner decisions and rationale:
  [#614](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-614/ai-first-animation/README.md).
  The owner-approved [#808 exception](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-808/animation/README.md) uses a
  pure time-driven canvas, a dark card moving between episode states, no pause button and the final
  frame under reduced motion. Its course page and Home card use duotone Phosphor geometry from
  `apps/web/src/features/ai-engineering-course/ui/course-icons.tsx` instead of `lucide-react`.

## Reader controls

Owner decision #1591 (accepted prototype A, desktop and mobile): Material action panels group
Back, Save, Studied and Share at the left, with Next at the right. Repeat the same panel before
the title and after practice/workspace. Owner correction 2026-10-30 (#1867): on an available
Material page the end panel is the only navigation after the text; no previous/next footer or
supplementary return footer repeats it below. A locked course lesson has no end action panel
and keeps the «Шаги курса» footer. Omit Next when no successor exists. Preserve the computed Back
destination, canonical sharing address and existing mutation adapters. The article has no
automatic contents disclosure.

Use 44 px controls with 16 px icons, 14 px labels and a 54 px panel at normal text size.
Owner decision 2026-10-27 (#1731): Next keeps its 44 px hit area, with a 36 px visible surface
inset by 4 px above and below on desktop and mobile, in both action panels.
Allow the panel and action group to wrap whenever enlarged text, recovery actions or narrow
embedding cannot fit one row. Keep accessible names when labels
become visually hidden. Desktop shows labels; below 64rem viewport width or at most 620 px panel
container width, hide Save/Share labels. At most 390 px container width, hide Studied's label;
at most 290 px also hide Back/Next labels. The accepted 390 px phone view keeps Back/Next text.
Compact study controls remain ghost buttons; saved actions use the existing semantic state tokens.
Both panels share saved state, pending commands and failures. Loading/access frames reserve the
same top panel geometry. Share feedback and its manual-copy field appear beside the activated panel.
These rules supersede the earlier #1336/#1362 action-panel layout and sizes only.

The existing lesson navigation and typography remain unchanged:

| Reader element | Phone size |
| --- | --- |
| Floating standalone lesson pager | 146 × 46 px; 44 px arrow controls |
| Standalone title / prose | 22 px / 15 px |
| Quiz heading, question and choices | 14 px |

The reading button keeps its geometry and the reader's scroll position while saving. Use the
shared fast motion token for press feedback and a crossfade between unread and saved icons;
do not spin the icon. Keep the current saved state until the command succeeds, expose pending
with `aria-busy` and the status message, and remove transitions under reduced motion.

- Keep touch targets at least 44 px high. Size ordinary action buttons to their labels with
  12 px horizontal padding and 8 px gaps; do not add a fixed broad width or oversized vertical
  padding. Full-width actions need a named layout reason.
- In checked programme context, Course B supplies the course frame (#1414, owner 2026-10-13):
  a 272 px left chapter rail, position/title, the matching Material action panels, and
  a desktop previous/next footer with neighbor titles on task pages, which have no end action panel
  (available Material pages end with the action panel, #1867). Reserve this composition in shared
  pending and access states; a pending Material page in a programme reserves no footer. Owner
  correction 2026-10-15: a floating rounded lesson dock without backdrop blur
  holds previous/next arrows, chapter/step position and a programme opener; its breakpoint and
  styling follow the 2026-10-30 correction below. Owner correction
  2026-10-27 (#1748): bottom navigation belongs only to learning, including programme sections
  and materials. The course landing keeps its existing action text and button without a bottom bar.
  Keep the compact pill styling of the programme: the current section has a dark surface and
  visible label, other sections use named icons. The lesson bar keeps the dark programme opener and
  the bar shape. The return link to the course learning page lives at the top of the
  expanded programme, never in the dock; its target is the learning page, not the landing page.
  Supplementary materials keep programme disclosure without step arrows.
  Keep all text within the surface; reflow at enlarged text sizes and reserve the bar's actual height
  after programme content so its final action remains reachable. Its bottom sheet leaves
  a dismissible top gap and shows the rail content for the current chapter. Close the sheet on navigation, route hide
  and desktop resize. Owner correction 2026-10-30 (#1854): the lesson dock serves phones and
  tablets below 64rem, at most 22rem wide with at least 24 px side margins. Previous and next are
  44 px round buttons on the secondary surface; the dark centre shows a list icon (hidden on the
  narrowest phones), «Программа», a caption that describes the button and an upward chevron. The caption reads
  «Пройдено N из M» for the chapter once the reader's progress is known, otherwise the chapter and
  step position; on a supplementary document it reads «Дополнительный материал». Tablets keep the task-page previous/next footer, and their sheet fits its content. The
  programme sections bar keeps its compact width and stays phone-only. At 64rem the rail stays visible.
  Owner decision 2026-11-15 (#2158): from 64rem the reader can collapse the rail of a course lesson
  with a 44 px icon button «Свернуть меню уроков» in the «Страница курса» row. The collapsed rail
  leaves a 44 px strip holding only the icon button «Развернуть меню уроков» (the same accessible
  name and hover hint, no caption); the lesson column keeps 43rem and moves to the centre of the
  frame. The choice is remembered in this browser (`inside.course-menu.v1`), survives navigation
  between lessons and applies before the first paint. Focus moves to the control that appears; the
  column shift uses the fast motion token and none under reduced motion. Phones, tablets and the
  outline of materials outside a course are unchanged.
  Prose uses 16 px below 80rem and 18 px above; retain 15 px phone prose.
  Keep the mobile course heading at 20 px; omit format, course and topic metadata.
  Rail rows use 16 px and 1.6 line height. Keep step titles at weight 400 in every selection
  state so their wrapping stays stable (#1854, owner 2026-10-30). Each marker shows the reader's
  saved progress: a filled check for a passed step, an empty ring for an unpassed one, a neutral
  dot while progress is unknown or for a guest. Passed titles are muted, unpassed ones use
  foreground text. Only the current step uses the action colour: an action dot with a soft halo
  and a muted row fill. A neutral line joins the markers. While a supplementary document opened
  from a step is shown, only its «Дополнительные материалы» row is current (owner 2026-11-14); the
  originating step keeps the same progress marker as any other step, without action colour, row
  fill or an extra centre dot, and a 12 px muted caption «вы пришли отсюда» follows its title.
  The rail heading names the shown chapter, wrapping up to three lines at 1.4 line height, with
  its ordinal out of the chapter count. Below it, a signed-in reader sees a thin progress bar and
  «N из M» over the chapter's rows (announced as «Пройдено N из M»); otherwise a plain divider.
  Rail rows and the current-step fill keep a 12 px gap from the rail's scrollbar.
  Activating it replaces the step list in place with the chapter list and never overlays the
  reading column. The heading then reads «Выберите главу» with the chapter count and course
  progress. Chapter rows differ from step rows: a number column, a title clamped to two lines and
  a right-aligned «N/M» count, with a check once every row is passed; the reading chapter has a
  muted fill and a visually hidden «вы здесь» label. Choosing a chapter or pressing Escape
  restores the step list and returns focus to the heading. While another chapter is shown,
  «Вы читаете главу N» with «К текущему шагу» returns to the reading chapter.
  A Task counts as passed only when its persisted submission timestamp is present, including
  the currently open Task; until private statuses arrive, a Task is unknown, not unpassed. Keep
  the submitted state accessible without a visible label or date; an unsent review report does
  not count as a submission or imply acceptance by the author.
  Chapter titles wrap without clipping the chevron.
  The header shows the authored chapter ordinal and its mixed step position/count. Keep the legal
  footer only on course landing, purchase, payment and legal routes. Navigation rows make no personal access claim from guest-cached composition; target
  routes retain their access gates. Material ordinals/progress stay separate from mixed positions.
  Save, error, denial,
  unavailable, protected-body and standalone behavior remains unchanged.
- Outside checked programme context, keep the existing floating lesson pager and its one-line
  lesson number. The action panels follow #1591 above; the pager retains adjacent-lesson and
  programme navigation. Do not add a separate ordinal or product heading beneath the material.
- Outside checked course context, use 22 px on phones for the Reader title and 15 px with a 1.65 line height for its
  prose. Keep the established desktop sizes from their breakpoints. Learning outcomes remain in
  metadata and the editor; the reader has no outcomes panel.
  Reader headers omit the Material summary, including loading and access states
  (owner correction 2026-10-13).
- A collapsed callout is one 44 px summary row; put body padding only inside its open content.
- On phones, exercise titles, questions and choices use 14 px with compact padding; from `sm` they use 16 px.
- A quiz uses the shared semantic result colors, a result icon and a written result. A checked
  answer stays until «Ответить ещё раз» (owner decision 2026-11-13, interactive lessons v1); do not
  repeat the selected text.

The 44 px choice preserves comfortable touch targets while reducing visual bulk;
[W3C target-size guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced)
explains the enhanced size criterion. These sizes apply to Reader; they do not change other page
typography.

## Mobile control density

Owner correction 2026-10-12 (#1362): use a 36 px visible footprint for ordinary phone actions,
16 px action glyphs and choice indicators, and at least 44 px touch extent. Shared Button owns
the compact phone override for ordinary actions; small editor tool variants keep their size.
Multiline actions grow instead of clipping. Desktop sizing remains owned by each component.
Owner decision 2026-10-22: top-header controls use 20 px glyphs at every width, so header icons
match; a header Button opts out of the phone override with `data-glyph="header"`.
Keep input text at 16 px on phones; ordinary fields stay at least 44 px. Decorative artwork,
avatars and illustrations do not follow action-icon dimensions.

Course Material headers omit publication dates (owner decision 2026-10-14). Keep persisted dates unchanged. Course Task headers show chapter and step without task, product or requirement-version labels. Submission status belongs to the submission section, not the header. Keep requirement versions in submission validation and history.
