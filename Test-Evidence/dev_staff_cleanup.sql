-- Safe cleanup script for temporary development staff test accounts in local pathlab_db.
-- Preserves all existing users, patients, bookings, samples, payments, results, and test evidence.
-- Deactivates only the three temporary @pathlab.local accounts so they cannot log in.

BEGIN;

UPDATE users
SET is_active = FALSE
WHERE email IN (
  'test.admin@pathlab.local',
  'test.labtech@pathlab.local',
  'test.doctor@pathlab.local'
);

SELECT user_id, name, email, role, is_active
FROM users
WHERE email IN (
  'test.admin@pathlab.local',
  'test.labtech@pathlab.local',
  'test.doctor@pathlab.local'
)
ORDER BY user_id;

COMMIT;
