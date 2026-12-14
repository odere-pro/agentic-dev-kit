---
description: "A reference of the ste skill: vocabulary 2: Frontend and UI."
tags: [reference, house-rules, skills]
timestamp: 2026-12-08T05:25:39Z
---

<!-- lint-style: off imported standard with counter-examples -->

# Vocabulary 2: Frontend and UI

| | |
|---|---|
| **Part of** | STE-SD (Simplified Technical English for Software Development) |
| **Version** | 0.1 (draft, all terms are proposals) |
| **Date** | 2026-12-03 |
| **Owner** | Not assigned |
| **Review cycle** | 12 months |

**Scope:** The part of the software that the user sees and operates, and the code that builds it. This vocabulary also controls the names of user interface (UI) elements in documentation and in UI text.

## How to use this vocabulary

1. Use the term in the **Term** column. Do not use the words in the **Do not use** column.
2. A term has one home. If a term is in this file, no other vocabulary defines it.
3. If the same word has a second meaning in a different vocabulary, add the qualifier. See [Terms that need a qualifier](#terms-that-need-a-qualifier).
4. Use the same term in the code, in the documentation and in the UI text.

## Terms

### Structure of the UI

| Term | Type | Definition | Do not use |
|---|---|---|---|
| user interface (UI) | noun | The part of the software that the user sees and operates. | front end (for the visible part), GUI, skin |
| frontend | noun | The code that runs in the browser or on the device of the user. | client side (as a noun), front-end, front end |
| page | noun | A full screen of content that has its own URL. | screen (for a web application), site |
| view | noun | A part of a page that shows one set of data. A page can contain many views. | panel, pane, section (for this meaning) |
| layout | noun | The arrangement of UI elements on a page. | design (for this meaning), structure |
| UI component | noun | A reusable unit of UI code that has its own appearance and behavior. | component (alone), widget, control, element (for this meaning) |
| element | noun | One node of the document that the browser shows. Example: a `<button>` element. | tag, node (in general text) |
| route | noun | The mapping between a URL and the page that the frontend shows. | path (for this meaning), link |
| navigation | noun | The set of UI elements with which the user moves between pages. | nav, menu (for the full set) |
| single-page application (SPA) | noun | A web application that loads one document and changes its content without a full page load. | one-pager |

### UI elements

| Term | Type | Definition | Do not use |
|---|---|---|---|
| button | noun | An element that starts an action when the user clicks it. | CTA, link (if it starts an action) |
| link | noun | An element that moves the user to a different page or location. | hyperlink, button (if it only moves the user) |
| form | noun | A group of form fields that the user completes and sends. | — |
| form field | noun | One input in a form. | field (alone), input box, text box |
| label | noun | The visible text that names a form field or a UI element. | caption, title (for this meaning) |
| placeholder text | noun | The example text in an empty form field. It goes out of view when the user types. | hint, ghost text, watermark |
| checkbox | noun | An element that the user selects or clears. The user can select more than one in a group. | tick box, check box |
| radio button | noun | An element in a group in which the user can select only one. | option button |
| dropdown list | noun | An element that shows a list of options when the user clicks it. | dropdown (alone), combo box, select, picker |
| tab | noun | One of a set of labels that change the view in the same page. | — |
| menu | noun | A list of commands or destinations that opens when the user clicks an element. | — |
| dialog | noun | A window that opens on top of the page and that the user must answer or close. | modal, popup, pop-up, lightbox, overlay |
| tooltip | noun | A short text that shows when the pointer is on an element. | hover text, hint |
| notification message | noun | A short message that shows for some seconds and then goes out of view. | toast, snackbar, flash message |
| banner | noun | A message across the top of the page that stays until the user closes it or the condition ends. | ribbon, bar |
| data table | noun | A UI element that shows records in rows and columns. | table (alone), grid, list (for this meaning) |
| pagination control | noun | The UI element with which the user moves between pages of results. | pager, paginator |
| breadcrumb | noun | A row of links that shows the location of the page in the hierarchy. | trail |
| loading indicator | noun | An element that shows that the system is doing work. | spinner, throbber, loader |

### States of the UI

| Term | Type | Definition | Do not use |
|---|---|---|---|
| UI state | noun | The data that controls what the UI shows at one moment. | state (alone), view state |
| loading state | noun | The appearance of a view while its data is not yet available. | skeleton, shimmer |
| empty state | noun | The appearance of a view that has no data to show. | blank slate, zero state |
| error state | noun | The appearance of a view after an operation failed. | — |
| focus | noun | The property of the one element that receives keyboard input now. | — |
| UI event | noun | An action of the user or the browser that the code can react to. Examples: a click, a key press. | event (alone), interaction (for one action) |
| event handler | noun | A function that runs when a UI event occurs. | listener, callback (for this meaning) |

### Rendering and performance

| Term | Type | Definition | Do not use |
|---|---|---|---|
| client-side rendering | noun | The frontend builds the page in the browser. | CSR (without a definition) |
| server-side rendering | noun | The server builds the page and sends it to the browser. | SSR (without a definition) |
| hydration | noun | The step in which frontend code attaches event handlers to a page that the server built. | rehydration |
| bundle | noun | The file or files that contain the built frontend code. | build (for the file), blob |
| asset | noun | A static file that the page uses: an image, a font, a style sheet. | resource (for this meaning), static |
| lazy loading | noun | The frontend loads code or data only when the user needs it. | on-demand loading, deferred loading |
| code splitting | noun | The division of a bundle into smaller files that the browser loads separately. | chunking |
| page load time | noun | The time from the request for a page to the moment when the user can operate it. | speed, load speed |
| browser storage | noun | Data that the frontend saves in the browser of the user. | local storage (unless you refer to the `localStorage` API) |
| cookie | noun | A small item of data that the server asks the browser to save and send with each request. | — |

### Appearance

| Term | Type | Definition | Do not use |
|---|---|---|---|
| style sheet | noun | A file of rules that control the appearance of elements. | CSS (for the file), styles |
| design system | noun | The shared set of UI components, design tokens and rules of the product. | style guide (for this meaning), UI kit, pattern library |
| design token | noun | A named value for a color, a size or a space that all UI components use. | variable (for this meaning), constant |
| theme | noun | A set of design token values that changes the appearance of the full UI. Example: the dark theme. | skin, mode (for appearance) |
| responsive layout | noun | A layout that changes with the width of the viewport. | adaptive layout, mobile-friendly |
| viewport | noun | The visible area of the page in the browser. | window (for this meaning), screen size |
| breakpoint | noun | A viewport width at which the layout changes. | — |

### Accessibility and language

| Term | Type | Definition | Do not use |
|---|---|---|---|
| accessibility | noun | The property that people with disabilities can use the UI. | a11y (without a definition), usability (for this meaning) |
| screen reader | noun | Software that reads the content of the UI aloud. | — |
| keyboard navigation | noun | The operation of the UI with the keyboard only. | tabbing |
| alternative text | noun | The text that describes an image for a user who cannot see it. | alt tag, alt text, image description |
| contrast ratio | noun | The difference in brightness between text and its background. | — |
| UI text | noun | All words that the UI shows: labels, messages, button text. | copy, microcopy, strings (in documentation) |
| internationalization | noun | The design of the software so that it can support many languages and regions. | i18n (without a definition) |
| localization | noun | The adaptation of the software for one language and region. | l10n (without a definition), translation (for the full process) |
| locale | noun | The identifier of a language and a region. Example: `sv-SE`. | language (if the region is also important) |

### Design work

| Term | Type | Definition | Do not use |
|---|---|---|---|
| wireframe | noun | A simple drawing of a page that shows the layout without the final appearance. | sketch, skeleton |
| mockup | noun | A static image of a page with its final appearance. | comp, design (for the image), visual |
| prototype | noun | A model of the UI that the user can operate, made to test an idea. | demo, proof of concept (for UI) |
| user flow | noun | The sequence of pages and actions that a user does to complete one task. | journey (for one task), funnel, happy path |

## Technical verbs

| Verb | Approved meaning |
|---|---|
| click | To push and release the pointer button on an element. For a touch screen, use *tap*. |
| tap | To touch an element on a touch screen. |
| type | To enter text with the keyboard. |
| scroll | To move the content of the page in the viewport. |
| render | To build the visible output from code and data. |
| drag | To move an element while the pointer button is down. |
| clear | To remove the selection from a checkbox or the text from a form field. |

## Terms from other vocabularies

Do not define these terms here. Use them as the other vocabulary defines them.

| Term | Home |
|---|---|
| API, endpoint, payload, pagination, input validation | Vocabulary 3: Backend and data |
| session, access token | Vocabulary 7: Security and privacy |
| visual regression test, end-to-end test | Vocabulary 5: Testing and quality |

## Terms that need a qualifier

| Word | In this vocabulary | In a different vocabulary |
|---|---|---|
| component | UI component | component (Vocabulary 1) |
| state | UI state | state (Vocabulary 1) |
| event | UI event | event (Vocabulary 1) |
| table | data table | table (Vocabulary 3) |
| field | form field | field (Vocabulary 3) |
| view | view | database view (Vocabulary 3) |
| pagination | pagination control | pagination (Vocabulary 3) |
| validation | form validation: the check of form fields in the browser | input validation (Vocabulary 3) |
