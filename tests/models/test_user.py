# -*- coding: utf-8 -*-
from braybotinho.ext.database import db, move_legacy_database
from braybotinho.models.user import UserModel, flush_activity, needs_listeners, pending_activity, record_activity


def test_activity_is_batched_and_keeps_the_rest_of_the_profile():
    user = UserModel.get_or_create("u-activity", name="ana", last_message="oi", last_channel="c1")
    user.update_cookie(daily=True, eat=1)
    record_activity("u-activity", name="ana", last_message="mensagem nova", last_channel="c2", last_color="#000")
    # ainda não foi para o banco, mas quem lê a ficha já vê o dado novo
    assert db.fetchone("SELECT last_message FROM users WHERE id = 'u-activity'")[0] == "oi"
    assert UserModel.get("u-activity").last_message == "mensagem nova"
    record_activity("u-sem-cadastro", name="x", last_message="y", last_channel="c", last_color="")
    assert flush_activity() == 2
    assert pending_activity("u-activity") is None
    assert tuple(db.fetchone("SELECT last_message, last_channel FROM users WHERE id = 'u-activity'")) == ("mensagem nova", "c2")
    assert UserModel.get("u-activity").cookies.count == 1
    assert db.fetchone("SELECT COUNT(*) FROM users WHERE id = 'u-sem-cadastro'")[0] == 0  # não cria cadastro


def test_needs_listeners_only_with_afk_or_reminders():
    user = UserModel.get_or_create("u-listeners", name="bia")
    assert needs_listeners("u-listeners") is False
    user.update_status(online=False, alias="afk", message="almoço")
    assert needs_listeners("u-listeners") is True
    UserModel.get("u-listeners").update_status(online=True)
    assert needs_listeners("u-listeners") is False


def test_ranking_per_channel():
    UserModel.get_or_create("u-rank1", name="rank1").join_ranking("biceps", "canal-a")
    UserModel.get_or_create("u-rank2", name="rank2").join_ranking("biceps", "canal-b")
    assert "rank1" in UserModel.ranking_names("biceps", "canal-a")
    assert "rank2" not in UserModel.ranking_names("biceps", "canal-a")
    assert {"rank1", "rank2"} <= set(UserModel.ranking_names("biceps"))


def test_move_legacy_database(tmp_path):
    (tmp_path / "bobotinho.db").write_text("antigo")
    (tmp_path / "bobotinho.db-wal").write_text("wal")
    new = tmp_path / "braybotinho.db"
    move_legacy_database(new)
    assert new.read_text() == "antigo" and (tmp_path / "braybotinho.db-wal").exists()
    assert not (tmp_path / "bobotinho.db").exists()
    move_legacy_database(new)  # de novo: não faz nada
    assert new.read_text() == "antigo"
