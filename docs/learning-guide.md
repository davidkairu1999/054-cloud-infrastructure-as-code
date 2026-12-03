# Learning guide

Personal documentation review, a source walkthrough and an independent implementation remain pending. Do not mark this project Completed based on generated code or passing CI.

Read `versions.tf`, root variables/main/outputs, `modules/local-stack`, `scripts/lab.py`, Terraform tests, then `modules/private-storage`. Finally inspect the CI workflow and sanitized runtime evidence.

Prediction exercises:

- Predict the first plan's resource count and distinguish Docker containers, network and retained image.
- Predict the detailed exit code after a successful apply with no configuration changes.
- Predict the exact action after deleting only the tracked alpha container.
- Predict what teardown does to the shared base image and why it must be retained.
- Predict which validation rejects a remote Docker endpoint, duplicate port or unrelated project prefix.

Debugging exercises:

- Compare a container's configured health probe with an actual successful host HTTP request. Explain why both checks matter.
- Read the ownership guard and explain why matching names alone are insufficient before deletion.
- Trace the isolated backend path. Explain what could go wrong if two environments shared state.
- Inspect a deliberately invalid configuration through a mocked test and explain what the mock cannot establish about real infrastructure.
- Reproduce a provider/schema error without removing the lock file or changing global settings.

Interview questions:

1. How do desired state, observed state and a saved plan differ?
2. Why can a plan detect drift without changing infrastructure?
3. Why is a zero-change plan useful evidence but not an application availability guarantee?
4. What makes state files sensitive, even when this particular lab stores no secrets?
5. What does a provider checksum lock guarantee, and what maintenance does it still require?
6. What can a mocked AWS provider test prove, and what requires an authorized real deployment?

Reserved independent challenge — **unimplemented**: add an independently isolated second environment, then prove separate state, resource ownership and teardown. This must be the user's own implementation and verified practice.
