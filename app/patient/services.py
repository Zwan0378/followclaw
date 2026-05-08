"""
Patient business logic.

Currently empty — Patient rows are created automatically by the triage
pipeline when a new Telegram chat_id is seen (see app.message.services).

Future operations will live here:
  - update_patient_demographics(patient_id, payload)
  - soft_delete_patient(patient_id, by_user)
  - get_patient_history(patient_id) — joins conversations + messages
"""
