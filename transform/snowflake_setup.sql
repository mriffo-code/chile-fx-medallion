-- =====================================================================
-- chile-fx-medallion : one-time Snowflake setup (P1-T3)
-- Run in Snowsight as ACCOUNTADMIN ("Run All"). Safe to re-run.
-- No secrets in this file: service users authenticate with RSA key pairs
-- (keys are generated locally by scripts/gen_snowflake_keys.py).
-- =====================================================================
USE ROLE ACCOUNTADMIN;

-- 1) Compute: smallest warehouse, suspends after 60 s idle --------------
CREATE WAREHOUSE IF NOT EXISTS WH_XS
  WAREHOUSE_SIZE = XSMALL
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

-- 2) Storage: medallion schemas ----------------------------------------
CREATE DATABASE IF NOT EXISTS FX;
CREATE SCHEMA IF NOT EXISTS FX.RAW;
CREATE SCHEMA IF NOT EXISTS FX.SILVER;
CREATE SCHEMA IF NOT EXISTS FX.GOLD;

-- 3) Roles ---------------------------------------------------------------
CREATE ROLE IF NOT EXISTS TRANSFORMER;
CREATE ROLE IF NOT EXISTS REPORTER;
GRANT ROLE TRANSFORMER TO ROLE SYSADMIN;
GRANT ROLE REPORTER TO ROLE SYSADMIN;

-- TRANSFORMER: everything on FX, uses WH_XS (dbt owns the tables it creates)
GRANT USAGE ON WAREHOUSE WH_XS TO ROLE TRANSFORMER;
GRANT ALL ON DATABASE FX TO ROLE TRANSFORMER;
GRANT ALL ON ALL SCHEMAS IN DATABASE FX TO ROLE TRANSFORMER;
GRANT ALL ON FUTURE SCHEMAS IN DATABASE FX TO ROLE TRANSFORMER;

-- REPORTER: read-only, GOLD only
GRANT USAGE ON WAREHOUSE WH_XS TO ROLE REPORTER;
GRANT USAGE ON DATABASE FX TO ROLE REPORTER;
GRANT USAGE ON SCHEMA FX.GOLD TO ROLE REPORTER;
GRANT SELECT ON ALL TABLES IN SCHEMA FX.GOLD TO ROLE REPORTER;
GRANT SELECT ON FUTURE TABLES IN SCHEMA FX.GOLD TO ROLE REPORTER;
GRANT SELECT ON ALL VIEWS IN SCHEMA FX.GOLD TO ROLE REPORTER;
GRANT SELECT ON FUTURE VIEWS IN SCHEMA FX.GOLD TO ROLE REPORTER;

-- 4) Service users (TYPE=SERVICE: no password, key-pair only) -----------
CREATE USER IF NOT EXISTS DBT_USER
  TYPE = SERVICE
  DEFAULT_ROLE = TRANSFORMER
  DEFAULT_WAREHOUSE = WH_XS
  DEFAULT_NAMESPACE = FX.SILVER
  COMMENT = 'dbt + Airflow (key-pair auth)';
CREATE USER IF NOT EXISTS PBI_USER
  TYPE = SERVICE
  DEFAULT_ROLE = REPORTER
  DEFAULT_WAREHOUSE = WH_XS
  DEFAULT_NAMESPACE = FX.GOLD
  COMMENT = 'Power BI, read-only GOLD (key-pair auth)';
GRANT ROLE TRANSFORMER TO USER DBT_USER;
GRANT ROLE REPORTER TO USER PBI_USER;
-- Public keys are set by .secrets/set_rsa_keys.sql (generated locally, not committed).

-- 5) Bronze stage --------------------------------------------------------
-- INTERNAL stage. The AWS Free plan's resource control policy denies s3:*/sts:* to
-- principals outside the AWS organization, so Snowflake cannot assume our role.
-- load/s3_to_stage.py PUTs new bronze files here with our own AWS session.
-- (On a paid AWS plan, swap to the storage integration below: same COPY, no PUT.)
CREATE STORAGE INTEGRATION IF NOT EXISTS s3_int
  TYPE = EXTERNAL_STAGE
  STORAGE_PROVIDER = 'S3'
  ENABLED = TRUE
  STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::396662007123:role/snowflake-s3-reader'
  STORAGE_ALLOWED_LOCATIONS = ('s3://chile-fx-medallion-f12a4e/bronze/');

CREATE STAGE IF NOT EXISTS FX.RAW.BRONZE_STAGE
  FILE_FORMAT = (TYPE = JSON)
  COMMENT = 'Internal copy of S3 bronze/ (see load/s3_to_stage.py)';
GRANT READ, WRITE ON STAGE FX.RAW.BRONZE_STAGE TO ROLE TRANSFORMER;

-- 6) Bronze landing table ----------------------------------------------
CREATE TABLE IF NOT EXISTS FX.RAW.INDICATORS (
  src_file  STRING,
  loaded_at TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP(),
  payload   VARIANT
);
GRANT OWNERSHIP ON TABLE FX.RAW.INDICATORS TO ROLE TRANSFORMER COPY CURRENT GRANTS;

-- 7) Only needed for the storage-integration path (paid AWS plan):
--    STORAGE_AWS_IAM_USER_ARN  -> snowflake_iam_user_arn
--    STORAGE_AWS_EXTERNAL_ID   -> snowflake_external_id
DESC INTEGRATION s3_int;
