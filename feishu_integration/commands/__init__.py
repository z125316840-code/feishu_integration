import click


@click.group()
def feishu():
    """Feishu integration management commands."""
    pass


@feishu.command()
def start_bridge():
    """Start the Feishu WebSocket bridge for bot and card interactions."""
    from feishu_integration.bridge.ws_client import start_bridge

    click.echo("Starting Feishu WebSocket bridge...")
    start_bridge()


@feishu.command()
def stop_bridge():
    """Stop the Feishu WebSocket bridge."""
    click.echo("Stopping Feishu WebSocket bridge...")
    import frappe
    frappe.log("Feishu bridge stop requested")


@feishu.command()
def status():
    """Check Feishu integration status."""
    import frappe

    settings = frappe.get_single("Feishu Settings")
    click.echo(f"Feishu Integration Status:")
    click.echo(f"  Enabled: {settings.enabled}")
    click.echo(f"  App ID: {settings.app_id}")
    click.echo(f"  Bot Name: {settings.bot_name}")
    click.echo(f"  NLP Enabled: {settings.enable_nlp}")
    click.echo(f"  Redirect Domain: {settings.redirect_domain or 'auto-detect'}")

    mapped_count = frappe.db.count("User", {"feishu_user_id": ("!=", "")})
    total_users = frappe.db.count("User")
    click.echo(f"  Mapped Users: {mapped_count}/{total_users}")


commands = [feishu]
