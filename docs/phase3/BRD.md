# Kairos Phase 3 Business Requirements Document

| Document control | Value |
| --- | --- |
| Version | 1.0 |
| Status | Draft for scope approval |
| Baseline | [Phase 2 BRD](../phase2/BRD.md) |
| Product scope | [Kairos BRD](../BRD.md) |

## 1. Objective

Let a user connect a language model they control and use it on demand in their Kairos workspace. The user chooses what content to send, where it is processed, and whether to use the result. The proposed first workflow is summarizing a selected note.

## 2. Scope and technology

Phase 3 extends the React.js, FastAPI, and PostgreSQL application with an optional model connection. The release requires at least one of the two connection options below. The first option to ship is a release decision.

| Connection option | What the user provides | Where requests are processed |
| --- | --- | --- |
| Local LLM | A supported model running on the same device, including the local connection details and model choice where required. | On the device running the model. Kairos keeps the selected content off its own backend and external AI providers for local model requests. |
| Bring your own key (BYOK) | A supported hosted provider, their own API key, and a model choice where required. | At the selected provider. Requests use the user's provider account and are subject to that provider's limits and billing. |

Core Kairos features remain available without a model connection. Phase 2's offline workspace remains read-only. Offline model use depends on whether the local connection works with the supported device and app configuration. Hosted models require connectivity.

## 3. Business requirements

### 3.1 Model connection

| ID | Requirement |
| --- | --- |
| P3-CON-01 | A user can configure an available connection option, see its selected model and processing destination, and test that it works without sending workspace content. |
| P3-CON-02 | A user can update or disconnect their model connection. After disconnection, Kairos cannot use that connection for new requests. |
| P3-CON-03 | If a configured connection fails, Kairos explains the failure and lets the user retry or change settings. Changing the processing destination requires the user's selection. |

### 3.2 Local model option

| ID | Requirement |
| --- | --- |
| P3-LOC-01 | On a supported device, the user can connect Kairos to an already-running local model and run the enabled workflow through that model. |
| P3-LOC-02 | If the model is stopped or unreachable, Kairos reports it as unavailable. The user can retry after restoring the local connection. |

### 3.3 BYOK option

| ID | Requirement |
| --- | --- |
| P3-KEY-01 | A user can add, test, replace, and remove their own API key for a supported hosted provider. Kairos explains that the provider may charge for requests. |
| P3-KEY-02 | Kairos masks the key, uses it only for the user's selected provider, and keeps it out of workspace data, request logs, and error messages. A different Kairos account cannot access or use the key. |
| P3-KEY-03 | Kairos makes common provider failures actionable, including an invalid key, a provider limit, or an unavailable model. Removing the key prevents further use of it by Kairos. |

### 3.4 User-initiated model workflow

| ID | Requirement |
| --- | --- |
| P3-AI-01 | A user can select a note and request a summary. Before sending, Kairos identifies the note and processing destination. |
| P3-AI-02 | A request sends only the content needed for the selected action. Unselected notes, routines, and calendar history stay outside the request. |
| P3-AI-03 | Kairos displays the result for review and lets the user copy or dismiss it. Generating or dismissing a result leaves the saved note intact. |

## 4. Acceptance criteria

| ID | Scenario | Phase 3 passes when |
| --- | --- | --- |
| P3-AC-01 | Use Kairos without AI | A user with no model configured can use Notes, Today, Routines, and Calendar as before. |
| P3-AC-02 | Configure and remove a connection | Test the enabled connection using a request with no workspace data. Disconnect it and verify Kairos cannot submit another request using that connection. |
| P3-AC-03 | Generate a note summary | Select one of two notes and request a summary. Verify the selected note and destination are disclosed before submission, the request uses only the chosen note, and copying or dismissing the result leaves both notes intact. |
| P3-AC-04 | Verify local processing | If the local option ships, generate a summary with a supported local model and verify the note is sent only to that model on the device. Stop the model and verify Kairos reports it as unavailable. |
| P3-AC-05 | Verify hosted access and key handling | If BYOK ships, test an invalid key, replace it with a valid key, and generate a summary through the selected provider. Verify that another account cannot use the key and that the key is absent from application logs and user-facing errors. Remove the key and verify that new requests require credentials. |

## 5. Decisions before implementation

| Area | Decision |
| --- | --- |
| Release option | Choose local LLM, BYOK, or both for the first Phase 3 release. |
| Model support | Confirm the supported local runtimes or hosted providers and models. For local use, confirm supported desktop browsers, installed PWA behavior, and whether operation without internet is a release requirement. |
| First workflow | Approve note summarization as the first action and decide whether a selected day's plan or completed work should be supported in a later workflow. |
| Key storage | For BYOK, decide whether credentials are session-only or can be saved, where they are stored, and whether they can be used from another signed-in device. |
| Request and response retention | Decide whether generated responses can be saved, what request metadata Kairos retains, and what to tell users about hosted provider retention. |

Phase 3 is ready for sign-off when the release decisions are resolved and the common acceptance scenarios and those for each shipping connection option pass.
