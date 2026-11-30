-- Controlled development-only script to inspect existing staff users
-- and insert temporary verified test accounts in local pathlab_db without
-- using the unauthenticated /api/auth/register/user bootstrap path.
--
-- LOCAL CREDENTIAL SETUP (DO NOT COMMIT USABLE PASSWORD HASHES):
-- 1. Generate a BCrypt hash ($2a$10$...) locally using Spring Security's
--    BCryptPasswordEncoder (e.g., via a local Java snippet or Python bcrypt)
--    for a temporary password chosen only for your local test session.
-- 2. Replace '<GENERATE_BCRYPT_HASH_LOCALLY>' below before executing locally
--    against pathlab_db: psql -U postgres -d pathlab_db -f dev_staff_setup.sql
-- 3. Deactivate the temporary accounts after Phase 5 testing via dev_staff_cleanup.sql.

SELECT user_id, name, email, role, is_active FROM users ORDER BY user_id;

INSERT INTO users (name, email, role, password, is_active)
VALUES
  ('Temp Test Admin', 'test.admin@pathlab.local', 'admin', '<GENERATE_BCRYPT_HASH_LOCALLY>', TRUE),
  ('Temp Test LabTech', 'test.labtech@pathlab.local', 'lab_tech', '<GENERATE_BCRYPT_HASH_LOCALLY>', TRUE),
  ('Temp Test Doctor', 'test.doctor@pathlab.local', 'doctor', '<GENERATE_BCRYPT_HASH_LOCALLY>', TRUE)
ON CONFLICT (email) DO NOTHING;

SELECT user_id, name, email, role, is_active FROM users WHERE email LIKE '%@pathlab.local' ORDER BY user_id;
