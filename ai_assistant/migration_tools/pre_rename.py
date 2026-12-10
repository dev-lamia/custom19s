"""Run via Odoo --pre-upgrade-scripts, only on a backed-up existing database."""
from odoo.upgrade import util


def migrate(cr, version):
    cr.execute("SELECT name, state FROM ir_module_module WHERE name IN %s",
               [("chatter_log", "ai_assistant")])
    modules = dict(cr.fetchall())
    if "chatter_log" not in modules:
        return
    if modules["chatter_log"] not in ("installed", "to upgrade"):
        raise RuntimeError("chatter_log must be installed before renaming")
    if "ai_assistant" in modules:
        raise RuntimeError("Target module already registered; resolve collision on staging first")
    util.rename_module(cr, "chatter_log", "ai_assistant")
