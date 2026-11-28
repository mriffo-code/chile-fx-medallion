from scripts import gen_snowflake_keys as gen


def test_generates_keys_and_sql_without_overwriting(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "SECRETS", tmp_path)

    gen.main()
    priv = tmp_path / "dbt_user_rsa_key.p8"
    first = priv.read_bytes()
    sql = (tmp_path / "set_rsa_keys.sql").read_text()

    assert first.startswith(b"-----BEGIN PRIVATE KEY-----")
    assert "ALTER USER DBT_USER SET RSA_PUBLIC_KEY = 'MII" in sql
    assert "ALTER USER PBI_USER SET RSA_PUBLIC_KEY = 'MII" in sql
    assert "BEGIN" not in sql  # PEM headers stripped

    gen.main()  # second run keeps the existing keys
    assert priv.read_bytes() == first
