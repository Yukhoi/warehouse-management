-- Synthetic credentials for an isolated, ephemeral test server only.
CREATE ROLE e2e_runner LOGIN CREATEDB NOSUPERUSER NOCREATEROLE PASSWORD 'e2e-test-only';
CREATE DATABASE wms_test OWNER e2e_runner;
