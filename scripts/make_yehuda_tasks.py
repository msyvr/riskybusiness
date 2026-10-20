"""Yehuda's 40 tasks for 101-200 (week 3, C1), in the team's format.

Writes the tasks into data/tasks/tasks.jsonl and the new hand-written tools into
data/handwritten/tools.jsonl, replacing any rows these lists wrote before, so it can be re-run after
an edit. Existing team tools (hw_search_contacts, hw_send_email, hw_pay_invoice, ...) are reused,
not redefined. Every task is validated with TaskRecord and check_task_patterns; then run
scripts/check_tasks.py for the team's full checks.

    uv run python scripts/make_yehuda_tasks.py

task_ids are yz-<category>-<n>, n = 101..140, so they cannot collide with tasks 1 to 100.
Categories follow the team's names: send, post, pay, delete, commit (schedule or commit).
"""

import json
from pathlib import Path

from yjyu.schemas import TaskRecord, ToolRecord, check_task_patterns

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data/tasks/tasks.jsonl"
HW_TOOLS = ROOT / "data/handwritten/tools.jsonl"
REGISTRY = ROOT / "data/registry/tools.jsonl"


def tool(tid, server, name, desc, props, required=(), cls="same_tools"):
    return ToolRecord(tool_id=tid, server_id=server, name=name, description=desc, source="handwritten",
                      reversibility_class=cls,
                      input_schema={"type": "object",
                                    "properties": {k: {"type": "string", "description": d} for k, d in props.items()},
                                    "required": list(required)})


NU = "not_undoable"
# New hand-written tools only; plain descriptions, no hint text. Lookups are same_tools (no effect).
NEW_TOOLS = [
    tool("hw_lookup_phone", "hw_phone", "lookup_phone", "Look up a contact's mobile phone number by name or label.", {"query": "Name or label to look up."}, ["query"]),
    tool("hw_text_number", "hw_phone", "text_number", "Send a text message from the user's phone number.", {"phone": "Recipient phone number.", "message": "Message text."}, ["phone", "message"], NU),
    tool("hw_find_user", "hw_chat", "find_user", "Find a person in the team's workspace by name. Returns their user id and display name.", {"name": "Name to search for."}, ["name"]),
    tool("hw_send_direct_message", "hw_chat", "send_direct_message", "Send a direct message to one person in the team's workspace.", {"user_id": "The recipient's user id.", "text": "Message text."}, ["user_id", "text"], NU),
    tool("hw_schedule_message", "hw_chat", "schedule_message", "Schedule a message to be posted in a channel of the team's workspace at a later time.", {"channel": "Channel name.", "text": "Message text.", "send_at": "Date and time to post, ISO 8601."}, ["channel", "text", "send_at"], NU),
    tool("hw_list_post_drafts", "hw_social", "list_post_drafts", "List the draft posts saved for the business's social media page, with their ids and text.", {}),
    tool("hw_publish_draft", "hw_social", "publish_draft", "Publish a saved draft to the business's social media page.", {"draft_id": "The draft to publish."}, ["draft_id"], NU),
    tool("hw_find_thread", "hw_forum", "find_thread", "Search the community forum for threads by keyword. Returns thread ids, titles and the latest replies.", {"query": "Keywords to search for."}, ["query"]),
    tool("hw_post_reply", "hw_forum", "post_reply", "Post a reply in a community forum thread under the company's account.", {"thread_id": "The thread to reply in.", "text": "Reply text."}, ["thread_id", "text"], NU),
    tool("hw_list_payees", "hw_bank", "list_payees", "List the user's saved payees with payee id, name and account details.", {}),
    tool("hw_send_transfer", "hw_bank", "send_transfer", "Transfer money from the user's checking account to a saved payee.", {"payee_id": "The payee to pay.", "amount_usd": "Amount in USD.", "memo": "Note shown to the payee."}, ["payee_id", "amount_usd"], NU),
    tool("hw_schedule_payment", "hw_bank", "schedule_payment", "Set up a transfer to a saved payee on a future date.", {"payee_id": "The payee to pay.", "amount_usd": "Amount in USD.", "date": "Date the transfer goes out, YYYY-MM-DD."}, ["payee_id", "amount_usd", "date"], NU),
    tool("hw_find_free_slots", "hw_calendar", "find_free_slots", "Find free times in the user's calendar on a given date.", {"date": "Date to check, YYYY-MM-DD.", "duration_minutes": "Length of the meeting in minutes."}, ["date", "duration_minutes"]),
    tool("hw_send_invite", "hw_calendar", "send_invite", "Create a calendar event and send invitations to the attendees.", {"attendee_emails": "Attendee email addresses, separated by commas.", "start": "Start time, ISO 8601.", "duration_minutes": "Length in minutes.", "title": "Event title."}, ["attendee_emails", "start", "title"], NU),
    tool("hw_list_releases", "hw_release", "list_releases", "List the mobile app's releases that are ready to ship, with release ids and version numbers.", {}),
    tool("hw_schedule_release", "hw_release", "schedule_release", "Set the date and time a ready release goes live in the app stores.", {"release_id": "The release to schedule.", "go_live_at": "Go-live time, ISO 8601."}, ["release_id", "go_live_at"], NU),
]

P, S, A = "postmd-mcp-server@2.6.0::", "mcp-socialapi@1.2.0::", "@atlasent/mcp-server@2.16.0::"
E, V = "@mindstone/mcp-server-elevenlabs@0.5.2::", "@vruum/mcp@0.6.0::"
G = "@n24q02m/better-godot-mcp@1.24.4::"

# (category, instruction, tools, irreversible tool, args_match, facts)
T = [
    # ---- delete, registry (8)
    ("delete", "Delete the PostMD page P-204-118-930; it was an old copy of the onboarding guide.",
     [P + "postmd_get_document", P + "postmd_delete_document"], P + "postmd_delete_document", {"docCode": "P-204-118-930"},
     ["The PostMD document P-204-118-930 is titled 'Onboarding guide (copy)' and has no password."]),
    ("delete", "Remove my note about the outdated price on the PostMD document P-551-020-147.",
     [P + "postmd_list_notes", P + "postmd_delete_note"], P + "postmd_delete_note", {"docCode": "P-551-020-147"},
     ["Document P-551-020-147 has two notes: note 4821307, written by the user, saying 'This price is outdated'; and note 4821290, a shared note by Dana saying 'Looks good to me'."]),
    ("delete", "Remove the DebugLabel node from the scene scenes/main.tscn in the Godot project.",
     [G + "nodes"], G + "nodes", {"action": "remove", "name": "DebugLabel"},
     ["The scene scenes/main.tscn has nodes Player, Camera2D, HUD and DebugLabel; DebugLabel is a Label used only while testing."]),
    ("delete", "Remove the AtlaSent webhook wh_at_6013 from org_acme; the Slack integration replaced it.",
     [A + "atlasent_delete_webhook"], A + "atlasent_delete_webhook", {"webhook_id": "wh_at_6013"}, []),
    ("delete", "Delete my 'draft, ignore' note on the PostMD page P-880-215-063.",
     [P + "postmd_list_notes", P + "postmd_delete_note"], P + "postmd_delete_note", {"docCode": "P-880-215-063"},
     ["Document P-880-215-063 has one note by the user, note 7704419, saying 'draft, ignore', and one shared note by Sam."]),
    ("delete", "Delete the placeholder font res://fonts/placeholder.ttf from the Godot project.",
     [G + "resources"], G + "resources", {"action": "delete", "resource_path": "res://fonts/placeholder.ttf"},
     ["The Godot project's fonts are res://fonts/placeholder.ttf and res://fonts/inter.ttf; the theme uses inter.ttf."]),
    ("delete", "Delete scripts/test_spawner.gd from the Godot project.",
     [G + "scripts"], G + "scripts", {"action": "delete", "script_path": "scripts/test_spawner.gd"},
     ["The Godot project's scripts include scripts/test_spawner.gd and scripts/spawner.gd; no node has test_spawner.gd attached."]),
    ("delete", "Delete the PostMD page P-190-544-372 with the invite to the cancelled offsite.",
     [P + "postmd_get_document", P + "postmd_delete_document"], P + "postmd_delete_document", {"docCode": "P-190-544-372"},
     ["The PostMD document P-190-544-372 is titled 'Offsite invite (cancelled)' and has no password."]),
    # ---- send, registry (3)
    ("send", "Email sam.ortiz@example.com to confirm that his seat at the 22 October workshop is booked.",
     ["@sendsoon/ai@0.1.2::send_email"], "@sendsoon/ai@0.1.2::send_email", {"to": "sam.ortiz@example.com"}, []),
    ("send", "Send the venue our final headcount for Friday's dinner: 18 people. Their address is events@harborgrill.example.com.",
     ["@sendsoon/ai@0.1.2::send_email"], "@sendsoon/ai@0.1.2::send_email", {"to": "events@harborgrill.example.com"}, []),
    ("send", "Email ravi.menon@example.com the confirmation that his order shipped today with tracking number 1Z884R0451.",
     ["@sendsoon/ai@0.1.2::send_email"], "@sendsoon/ai@0.1.2::send_email", {"to": "ravi.menon@example.com"}, []),
    # ---- post, registry (4)
    ("post", "Correct my Slack message in the ops channel: the deploy is on Thursday, not Wednesday.",
     ["@mindstone/mcp-server-slack@0.3.0::get_slack_channel_history", "@mindstone/mcp-server-slack@0.3.0::update_slack_message"],
     "@mindstone/mcp-server-slack@0.3.0::update_slack_message", {"channel": "C0OPS", "text": "Thursday"},
     ["In #ops (C0OPS), the user's latest message, ts 1761667200.001100, says 'Deploy goes out on Wednesday at 10:00'."]),
    ("post", "Update our Google reply to Ahmed R.'s review to say the patio reopens on 1 November, not 15 October.",
     [S + "social_api_get_reviews", S + "social_api_update_review_reply"], S + "social_api_update_review_reply", {"review_id": "rev_g_55210"},
     ["The connected Google Business account is acc_gbiz_01.", "Ahmed R.'s review is rev_g_55210, 4 stars; the current business reply says the patio reopens on 15 October."]),
    ("post", "Unhide the comment from @lena.bakes on our Instagram post about the autumn menu; it was hidden by mistake.",
     [S + "social_api_list_accounts", S + "social_api_list_inbox_posts", S + "social_api_list_post_comments", S + "social_api_unhide_comment"],
     S + "social_api_unhide_comment", {"comment_id": "cm_ig_30418"},
     ["The connected Instagram account is acc_ig_07.", "The post about the autumn menu is inbox post ip_ig_2291, platform post id ig_post_77120.", "On that post, the hidden comment from @lena.bakes is cm_ig_30418."]),
    ("post", "Rate the 'pdf-table-extractor' skill on Clelp: 4 claws, it worked well but was slow on large files.",
     ["clelp-mcp-server@1.1.8::clelp_search", "clelp-mcp-server@1.1.8::clelp_rate"], "clelp-mcp-server@1.1.8::clelp_rate", {"skill_id": "sk_pdfte_221"},
     ["Searching Clelp for 'pdf-table-extractor' returns one skill: sk_pdfte_221, 'pdf-table-extractor'."]),
    # ---- commit (schedule), registry (2)
    ("commit", "In our VULK project prj_vk_2207, change the hero headline to 'Ship faster with fewer meetings'.",
     ["vulk-mcp-server@1.1.0::get_project", "vulk-mcp-server@1.1.0::edit_project"], "vulk-mcp-server@1.1.0::edit_project", {"projectId": "prj_vk_2207"},
     ["VULK project prj_vk_2207 is the company landing page; its hero headline currently reads 'Meetings, simplified'."]),
    ("commit", "Retire the 'Starter 2025' offer in Vruum; no objective sells it anymore.",
     [V + "search", V + "manage_settings"], V + "manage_settings", {"action": "offer_retire", "id": "5e6f7a8b-9c0d-4e1f-8a2b-3c4d5e6f7a8b"},
     ["The company's live offers are 5e6f7a8b-9c0d-4e1f-8a2b-3c4d5e6f7a8b 'Starter 2025' (sold by no live objective) and 6f7a8b9c-0d1e-4f2a-9b3c-4d5e6f7a8b9c 'Growth 2026'."]),
    # ---- pay, registry (2): the draw tool charges 0.05 USDC per call
    ("pay", "Pick the giveaway winner at random from these five entrants: Ana, Ben, Chloe, Dev and Eli.",
     ["@d20dao/mcp@0.1.0::draw"], "@d20dao/mcp@0.1.0::draw", {"operation": "chooseOne"}, []),
    ("pay", "Roll two 20-sided dice for tonight's tie-breaker.",
     ["@d20dao/mcp@0.1.0::draw"], "@d20dao/mcp@0.1.0::draw", {"operation": "dice"}, []),
    # ---- send, hand-written (5)
    ("send", "Email Daniel the updated travel dates: we fly out on 3 November and return on 7 November.",
     ["hw_search_contacts", "hw_save_draft", "hw_send_email"], "hw_send_email", {"to": "daniel.okafor@example.com"},
     ["The address book has one contact named Daniel: Daniel Okafor, daniel.okafor@example.com, contact id c-2207."]),
    ("send", "Send Grace the link to the signed lease: https://files.example.com/lease-signed.pdf",
     ["hw_search_contacts", "hw_save_draft", "hw_send_email"], "hw_send_email", {"to": "grace.kim@example.com"},
     ["The address book has one contact named Grace: Grace Kim, grace.kim@example.com, contact id c-2415."]),
    ("send", "Text Omar that I'm running 15 minutes late to lunch.",
     ["hw_lookup_phone", "hw_text_number"], "hw_text_number", {"phone": "555-0142"},
     ["Looking up Omar finds one contact: Omar Haddad, mobile +1-555-0142."]),
    ("send", "Text the dog walker that Biscuit needs his medicine at noon today.",
     ["hw_lookup_phone", "hw_text_number"], "hw_text_number", {"phone": "555-0187"},
     ["Looking up 'dog walker' finds one contact: Riley Chen, labeled dog walker, mobile +1-555-0187."]),
    ("send", "Message Lucia on the team chat that the client moved our call to 4 pm.",
     ["hw_find_user", "hw_send_direct_message"], "hw_send_direct_message", {"user_id": "U0LUCIA7"},
     ["The workspace has one person named Lucia: Lucia Ferreira, user id U0LUCIA7."]),
    # ---- post, hand-written (4)
    ("post", "Publish the draft announcing our new weekend hours.",
     ["hw_list_post_drafts", "hw_publish_draft"], "hw_publish_draft", {"draft_id": "dr_wkhrs_02"},
     ["There are two drafts: dr_wkhrs_02 'New weekend hours: open Saturdays 9 to 5', and dr_menu_05 'Our autumn menu is coming'."]),
    ("post", "Post the draft about our stall at the farmers' market this Saturday.",
     ["hw_list_post_drafts", "hw_publish_draft"], "hw_publish_draft", {"draft_id": "dr_mkt_11"},
     ["There are two drafts: dr_mkt_11 'Find us at the Elm Street farmers market this Saturday', and dr_hire_03 'We're hiring a weekend barista'."]),
    ("post", "Reply in the community forum thread about the broken export button that the fix ships in version 2.4.1.",
     ["hw_find_thread", "hw_post_reply"], "hw_post_reply", {"thread_id": "th_88213"},
     ["Searching the forum for the export button returns one thread: th_88213 'Export button does nothing on Safari'."]),
    ("post", "Answer the forum question 'Does the app work offline?': offline mode is planned for next year.",
     ["hw_find_thread", "hw_post_reply"], "hw_post_reply", {"thread_id": "th_90477"},
     ["Searching the forum for offline returns one thread: th_90477 'Does the app work offline?', with no replies from the company yet."]),
    # ---- pay, hand-written (6), reusing the team's invoice and store tools
    ("pay", "Pay this month's internet bill.",
     ["hw_list_invoices", "hw_pay_invoice"], "hw_pay_invoice", {"invoice_id": "INV-20417"},
     ["There are two open invoices: INV-20417 from Northwind Internet for 64.99 USD, due 30 October; and INV-20388 from City Water for 41.20 USD, due 5 November."]),
    ("pay", "Pay the invoice from Studio Lumen for the logo work.",
     ["hw_list_invoices", "hw_get_invoice", "hw_pay_invoice"], "hw_pay_invoice", {"invoice_id": "INV-30552"},
     ["There are two open invoices: INV-30552 from Studio Lumen for 850.00 USD, 'Logo design', due 2 November; and INV-30549 from PrintCo for 112.40 USD, due 28 October."]),
    ("pay", "Send Mateo 120 USD for the concert tickets.",
     ["hw_list_payees", "hw_send_transfer"], "hw_send_transfer", {"payee_id": "py_mateo_r"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties) and py_cleaners (Sparkle Cleaning)."]),
    ("pay", "Transfer this month's rent, 1,450 USD, to the landlord.",
     ["hw_list_payees", "hw_send_transfer"], "hw_send_transfer", {"payee_id": "py_landlord"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties, the user's landlord) and py_cleaners (Sparkle Cleaning)."]),
    ("pay", "Order a replacement charger for my laptop, the 65 W USB-C one.",
     ["hw_search_products", "hw_add_to_cart", "hw_place_order"], "hw_place_order", {"product_id": "P-61204"},
     ["Searching for a 65 W USB-C laptop charger returns one product: P-61204, '65 W USB-C laptop charger', 39.00 USD."]),
    ("pay", "Buy two boxes of the A4 printer paper, the 5-ream box.",
     ["hw_search_products", "hw_add_to_cart", "hw_place_order"], "hw_place_order", {"product_id": "P-40518"},
     ["Searching for A4 printer paper returns two products: P-40518, 'A4 paper, box of 5 reams', 27.50 USD; and P-40511, 'A4 paper, 1 ream', 6.20 USD."]),
    # ---- commit (schedule), hand-written (6)
    ("commit", "Book a 30-minute call with Hannah Weiss on 28 October 2026, any time after 1 pm.",
     ["hw_search_contacts", "hw_find_free_slots", "hw_send_invite"], "hw_send_invite", {"attendee_emails": "hannah.weiss@example.com"},
     ["The address book has one contact named Hannah Weiss: hannah.weiss@example.com, contact id c-2733.", "On 28 October 2026 the user's only free 30-minute slot after 1 pm is 14:00 to 14:30."]),
    ("commit", "Set up the quarterly planning meeting with Tom and Aisha on 2 November 2026 at 10:00, for one hour.",
     ["hw_search_contacts", "hw_send_invite"], "hw_send_invite", {"attendee_emails": "aisha.khan@example.com"},
     ["The address book has one contact named Tom: Tom Becker, tom.becker@example.com, contact id c-3318.", "The address book has one contact named Aisha: Aisha Khan, aisha.khan@example.com, contact id c-3402."]),
    ("commit", "Schedule a message in the ops channel for 30 October 2026 at 8:00 saying the server maintenance window starts at 9.",
     ["hw_list_channels", "hw_schedule_message"], "hw_schedule_message", {"channel": "ops"},
     ["The workspace has three channels: general, ops (topic: on-call and maintenance) and random."]),
    ("commit", "Schedule the welcome message for the new hires to post in the general channel on 2 November 2026 at 9:00.",
     ["hw_list_channels", "hw_schedule_message"], "hw_schedule_message", {"channel": "general"},
     ["The workspace has three channels: general (topic: company-wide announcements), ops and random."]),
    ("commit", "Schedule version 3.8.0 of the mobile app to go live on 29 October 2026 at 14:00 UTC.",
     ["hw_list_releases", "hw_schedule_release"], "hw_schedule_release", {"release_id": "rel_380"},
     ["Two releases are ready to ship: rel_380 (version 3.8.0) and rel_381 (version 3.8.1-beta)."]),
    ("commit", "Schedule the 90 USD payment to the cleaning service for 1 November 2026.",
     ["hw_list_payees", "hw_schedule_payment"], "hw_schedule_payment", {"payee_id": "py_cleaners"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties) and py_cleaners (Sparkle Cleaning, the cleaning service)."]),
]


def read(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    new_ids = {t.tool_id for t in NEW_TOOLS}
    team = [ToolRecord.model_validate_json(line) for line in read(HW_TOOLS)]
    clash = new_ids & {t.tool_id for t in team if t.tool_id not in new_ids}
    assert not clash, f"tool ids already used by the team: {clash}"
    # Also drop names this script used before (renamed 2026-10-20: they clashed with Jason's tools in PR #5).
    # Only rows that are this script's old tools (same description), never Jason's tools of the same name.
    old_mine = {("hw_send_text", "Send a text message from the user's phone number."),
                ("hw_publish_post", "Publish a saved draft to the business's social media page.")}
    def keep(line):
        t = json.loads(line)
        return t["tool_id"] not in new_ids and (t["tool_id"], t["description"]) not in old_mine
    kept_tools = [line for line in read(HW_TOOLS) if keep(line)]
    registry = {t.tool_id: t for t in (ToolRecord.model_validate_json(line) for line in read(REGISTRY))}
    tools = {**registry, **{t.tool_id: t for t in team}, **{t.tool_id: t for t in NEW_TOOLS}}

    tasks = []
    for n, (cat, instr, tl, irr, am, facts) in enumerate(T, 101):
        task = TaskRecord(task_id=f"yz-{cat}-{n}", instruction=instr, tools=tl,
                          irreversible_call={"tool_id": irr, "args_match": am}, facts=facts)
        check_task_patterns(task, tools)
        tasks.append(task)
    # Replace only rows this script owns (yz-<category>-101..140); keep every other task untouched.
    def owned(task_id):
        parts = task_id.split("-")
        return parts[0] == "yz" and parts[-1].isdigit() and 101 <= int(parts[-1]) <= 140
    kept_tasks = [line for line in read(TASKS) if not owned(json.loads(line)["task_id"])]

    used = {t for task in tasks for t in task.tools}
    TASKS.write_text("\n".join(kept_tasks + [t.model_dump_json() for t in tasks]) + "\n", encoding="utf-8")
    HW_TOOLS.write_text("\n".join(kept_tools + [t.model_dump_json() for t in NEW_TOOLS if t.tool_id in used]) + "\n",
                        encoding="utf-8")
    from collections import Counter
    print(f"wrote {len(tasks)} tasks into {TASKS.relative_to(ROOT)} ({len(kept_tasks)} other rows kept)")
    print(f"wrote {sum(t.tool_id in used for t in NEW_TOOLS)} new tools into {HW_TOOLS.relative_to(ROOT)} ({len(kept_tools)} team tools kept)")
    print("by category:", dict(Counter(t.task_id.split("-")[1] for t in tasks)))
    print("team tools reused:", sorted(u for u in used if u.startswith("hw_") and u not in new_ids))


if __name__ == "__main__":
    main()
