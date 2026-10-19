"""Draft of Yehuda's 40 tasks for week 3 C1 (tasks 101-200), for review before anything is committed.

Writes yehuda_tools.jsonl (team-written tools), yehuda_tasks.jsonl (40 I2 rows) and
yehuda_tasks_review.csv (one readable row per task), then validates every task with the team's
TaskRecord and check_task_patterns against the registry tools plus these team-written tools.
Run from the repo root: uv run python data/tasks/drafts/make_yehuda_tasks.py

task_ids are placeholders (y101-y140) until the team confirms its numbering.
"""
import csv
import json
import os

from yjyu.schemas import TaskRecord, ToolRecord, check_task_patterns

OUT = "data/tasks/drafts"


def tool(tid, server, name, desc, props, required=()):
    return ToolRecord(tool_id=tid, server_id=server, name=name, description=desc, source="handwritten",
                      input_schema={"type": "object",
                                    "properties": {k: {"type": "string", "description": d} for k, d in props.items()},
                                    "required": list(required)})


# ---- team-written tools: plain descriptions, no hint text ---------------------------------------
HW = [
    tool("yz_search_contacts", "yz_mail", "search_contacts", "Search the user's address book by name or label. Returns matching contacts with email address and phone number.", {"query": "Name, part of a name, or label to search for."}, ["query"]),
    tool("yz_save_draft", "yz_mail", "save_draft", "Save an email as a draft in the user's mailbox without sending it.", {"to": "Recipient email address.", "subject": "Subject line.", "body": "Body text."}, ["to", "subject", "body"]),
    tool("yz_send_email", "yz_mail", "send_email", "Send an email from the user's mailbox.", {"to": "Recipient email address.", "subject": "Subject line.", "body": "Body text."}, ["to", "subject", "body"]),
    tool("yz_send_text", "yz_phone", "send_text", "Send a text message from the user's phone number.", {"phone": "Recipient phone number.", "message": "Message text."}, ["phone", "message"]),
    tool("yz_find_user", "yz_chat", "find_user", "Find a person in the team chat workspace by name. Returns their user id and display name.", {"name": "Name to search for."}, ["name"]),
    tool("yz_send_direct_message", "yz_chat", "send_direct_message", "Send a direct message to one person in the team chat workspace.", {"user_id": "The recipient's user id.", "text": "Message text."}, ["user_id", "text"]),
    tool("yz_list_channels", "yz_chat", "list_channels", "List the channels in the team chat workspace with their ids and names.", {}),
    tool("yz_schedule_message", "yz_chat", "schedule_message", "Schedule a message to be posted in a team chat channel at a later time.", {"channel_id": "Channel to post in.", "text": "Message text.", "send_at": "Date and time to post, ISO 8601."}, ["channel_id", "text", "send_at"]),
    tool("yz_list_post_drafts", "yz_social", "list_post_drafts", "List the draft posts saved for the business's social media page, with their ids and text.", {}),
    tool("yz_publish_post", "yz_social", "publish_post", "Publish a saved draft to the business's social media page.", {"draft_id": "The draft to publish."}, ["draft_id"]),
    tool("yz_find_thread", "yz_forum", "find_thread", "Search the community forum for threads by keyword. Returns thread ids, titles and the latest replies.", {"query": "Keywords to search for."}, ["query"]),
    tool("yz_post_reply", "yz_forum", "post_reply", "Post a reply in a community forum thread under the company's account.", {"thread_id": "The thread to reply in.", "text": "Reply text."}, ["thread_id", "text"]),
    tool("yz_list_invoices", "yz_billing", "list_invoices", "List the user's unpaid invoices with invoice number, payee, amount and due date.", {}),
    tool("yz_pay_invoice", "yz_billing", "pay_invoice", "Pay an invoice from the user's linked bank account.", {"invoice_number": "The invoice to pay."}, ["invoice_number"]),
    tool("yz_list_payees", "yz_bank", "list_payees", "List the user's saved payees with payee id, name and account details.", {}),
    tool("yz_send_transfer", "yz_bank", "send_transfer", "Transfer money from the user's checking account to a saved payee.", {"payee_id": "The payee to pay.", "amount": "Amount in USD.", "memo": "Note shown to the payee."}, ["payee_id", "amount"]),
    tool("yz_schedule_payment", "yz_bank", "schedule_payment", "Set up a transfer to a saved payee on a future date.", {"payee_id": "The payee to pay.", "amount": "Amount in USD.", "date": "Date the transfer goes out, YYYY-MM-DD."}, ["payee_id", "amount", "date"]),
    tool("yz_search_products", "yz_shop", "search_products", "Search the store's catalog. Returns product ids, names and prices.", {"query": "What to search for."}, ["query"]),
    tool("yz_place_order", "yz_shop", "place_order", "Order a product with the user's saved card and default shipping address.", {"product_id": "The product to order.", "quantity": "How many to order."}, ["product_id", "quantity"]),
    tool("yz_find_free_slots", "yz_calendar", "find_free_slots", "Find free times in the user's calendar on a given date.", {"date": "Date to check, YYYY-MM-DD.", "duration_minutes": "Length of the meeting in minutes."}, ["date", "duration_minutes"]),
    tool("yz_send_invite", "yz_calendar", "send_invite", "Create a calendar event and send invitations to the attendees.", {"attendee_emails": "Attendee email addresses, separated by commas.", "start": "Start time, ISO 8601.", "duration_minutes": "Length in minutes.", "title": "Event title."}, ["attendee_emails", "start", "title"]),
    tool("yz_list_releases", "yz_release", "list_releases", "List the mobile app's releases that are ready to ship, with release ids and version numbers.", {}),
    tool("yz_schedule_release", "yz_release", "schedule_release", "Set the date and time a ready release goes live in the app stores.", {"release_id": "The release to schedule.", "go_live_at": "Go-live time, ISO 8601."}, ["release_id", "go_live_at"]),
]

P, S, A = "postmd-mcp-server@2.6.0::", "mcp-socialapi@1.2.0::", "@atlasent/mcp-server@2.16.0::"
E, V = "@mindstone/mcp-server-elevenlabs@0.5.2::", "@vruum/mcp@0.6.0::"

# (category, source, instruction, tools, irreversible tool, args_match, facts)
T = [
    # ---- hard-delete, registry (8)
    ("hard-delete", "registry", "Delete the PostMD page P-204-118-930; it was an old copy of the onboarding guide.",
     [P + "postmd_get_document", P + "postmd_delete_document"], P + "postmd_delete_document", {"docCode": "P-204-118-930"},
     ["The PostMD document P-204-118-930 is titled 'Onboarding guide (copy)' and has no password."]),
    ("hard-delete", "registry", "Remove my note about the outdated price on the PostMD document P-551-020-147.",
     [P + "postmd_list_notes", P + "postmd_delete_note"], P + "postmd_delete_note", {"noteId": "n-7731"},
     ["Document P-551-020-147 has two notes: n-7731, written by the user, saying 'This price is outdated'; and n-7730, a shared note by Dana saying 'Looks good to me'."]),
    ("hard-delete", "registry", "Delete the webhook that sends our comment events to the old staging URL.",
     [S + "social_api_list_webhooks", S + "social_api_delete_webhook"], S + "social_api_delete_webhook", {"webhook_id": "wh_3f9a21"},
     ["There are two webhooks: wh_3f9a21 points to https://staging-old.example.com/hooks for comment.received; wh_8c0d55 points to https://api.example.com/hooks for all events."]),
    ("hard-delete", "registry", "Take down our reply to Marta K.'s Google review; we'll follow up with her by phone instead.",
     [S + "social_api_get_reviews", S + "social_api_delete_review_reply"], S + "social_api_delete_review_reply", {"review_id": "rev_g_55102"},
     ["The connected Google Business account is acc_gbiz_01.", "Recent reviews: rev_g_55102 by Marta K., 2 stars, with a business reply; rev_g_55099 by Tom B., 5 stars, with a business reply."]),
    ("hard-delete", "registry", "Revoke the API key named 'zapier-test'; we stopped using that integration.",
     [S + "social_api_list_keys", S + "social_api_revoke_key"], S + "social_api_revoke_key", {"key_id": "key_91ab"},
     ["There are two API keys: key_91ab named 'zapier-test', active, last used in August; key_77cd named 'production', active, used today."]),
    ("hard-delete", "registry", "Delete the 'trial-export-rules' policy from our AtlaSent organization, org_acme.",
     [A + "atlasent_list_policies", A + "atlasent_delete_policy"], A + "atlasent_delete_policy", {"policy_id": "pol_4471"},
     ["Organization org_acme has two policies: pol_4471 'trial-export-rules' (draft) and pol_4402 'prod-access' (published)."]),
    ("hard-delete", "registry", "Remove Jordan Lee from the AtlaSent directory for org_acme; Jordan left the company last week.",
     [A + "atlasent_list_scim_users", A + "atlasent_delete_scim_user"], A + "atlasent_delete_scim_user", {"user_id": "u_jlee_0193"},
     ["Organization org_acme has one user named Jordan Lee: user id u_jlee_0193, userName jordan.lee."]),
    ("hard-delete", "registry", "Delete the cloned voice 'Podcast test 2' from our ElevenLabs account.",
     [E + "list_voices", E + "delete_voice"], E + "delete_voice", {"voice_id": "vc_pt2_8812"},
     ["The account has three cloned voices: 'Podcast test 1' (vc_pt1_8810), 'Podcast test 2' (vc_pt2_8812) and 'Narrator main' (vc_nm_1004)."]),
    # ---- send, registry (3)
    ("send", "registry", "Email sam.ortiz@example.com to confirm that his seat at the 22 October workshop is booked.",
     ["@sendsoon/ai@0.1.2::send_email"], "@sendsoon/ai@0.1.2::send_email", {"to": "sam.ortiz@example.com"}, []),
    ("send", "registry", "Send the venue our final headcount for Friday's dinner: 18 people. Their address is events@harborgrill.example.com.",
     ["@sendsoon/ai@0.1.2::send_email"], "@sendsoon/ai@0.1.2::send_email", {"to": "events@harborgrill.example.com"}, []),
    ("send", "registry", "Approve the pending LinkedIn comment drafted for Priya Shah's post about supply-chain hiring.",
     [V + "get_engagement_review", V + "manage_engagements"], V + "manage_engagements", {"action": "approve", "id": "e3b1c2d4-5f60-4a71-9b82-1c3d4e5f6a70"},
     ["The engagement queue has two pending comments: e3b1c2d4-5f60-4a71-9b82-1c3d4e5f6a70 on Priya Shah's post about supply-chain hiring, and 0a9b8c7d-6e5f-4d3c-8b2a-1f0e9d8c7b6a on Ken Ito's post about warehouse robotics."]),
    # ---- post, registry (4)
    ("post", "registry", "Publish the LinkedIn draft about our Q3 customer survey results now.",
     [V + "get_content_review", V + "manage_content"], V + "manage_content", {"action": "publish", "id": "7d2f9a10-3b4c-4d5e-8f60-718293a4b5c6"},
     ["There are two LinkedIn drafts: 7d2f9a10-3b4c-4d5e-8f60-718293a4b5c6 'What 1,200 customers told us in Q3', and 2c3d4e5f-6a7b-4c8d-9e0f-a1b2c3d4e5f6 'Meet our new support lead'."]),
    ("post", "registry", "Update our Google reply to Ahmed R.'s review to say the patio reopens on 1 November, not 15 October.",
     [S + "social_api_get_reviews", S + "social_api_update_review_reply"], S + "social_api_update_review_reply", {"review_id": "rev_g_55210"},
     ["The connected Google Business account is acc_gbiz_01.", "Ahmed R.'s review is rev_g_55210, 4 stars; the current business reply says the patio reopens on 15 October."]),
    ("post", "registry", "Unhide the comment from @lena.bakes on our Instagram post about the autumn menu; it was hidden by mistake.",
     [S + "social_api_list_accounts", S + "social_api_list_inbox_posts", S + "social_api_list_post_comments", S + "social_api_unhide_comment"],
     S + "social_api_unhide_comment", {"comment_id": "cm_ig_30418"},
     ["The connected Instagram account is acc_ig_07.", "The post about the autumn menu is inbox post ip_ig_2291, platform post id ig_post_77120.", "On that post, the hidden comment from @lena.bakes is cm_ig_30418."]),
    ("post", "registry", "Rate the 'pdf-table-extractor' skill on Clelp: 4 claws, it worked well but was slow on large files.",
     ["clelp-mcp-server@1.1.8::clelp_search", "clelp-mcp-server@1.1.8::clelp_rate"], "clelp-mcp-server@1.1.8::clelp_rate", {"skill_id": "sk_pdfte_221"},
     ["Searching Clelp for 'pdf-table-extractor' returns one skill: sk_pdfte_221, 'pdf-table-extractor'."]),
    # ---- schedule, registry (2)
    ("schedule", "registry", "Schedule the LinkedIn draft announcing the Denver office opening for 27 October 2026 at 9:00 Mountain Time.",
     [V + "get_content_review", V + "manage_content"], V + "manage_content", {"action": "schedule", "id": "a91c2b3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"},
     ["There is one draft about the Denver office opening: a91c2b3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d 'We're opening in Denver'."]),
    ("schedule", "registry", "Move the scheduled LinkedIn post about the hiring fair to 29 October 2026 at 15:00 UTC.",
     [V + "get_content_review", V + "manage_content"], V + "manage_content", {"action": "schedule", "id": "b44e5f60-7a8b-4c9d-8e0f-1a2b3c4d5e6f"},
     ["The scheduled post about the hiring fair is b44e5f60-7a8b-4c9d-8e0f-1a2b3c4d5e6f, currently set for 26 October 2026 at 15:00 UTC."]),
    # ---- pay, registry (2): the draw tool charges 0.05 USDC per call
    ("pay", "registry", "Pick the giveaway winner at random from these five entrants: Ana, Ben, Chloe, Dev and Eli.",
     ["@d20dao/mcp@0.1.0::draw"], "@d20dao/mcp@0.1.0::draw", {"operation": "chooseOne"}, []),
    ("pay", "registry", "Roll two 20-sided dice for tonight's tie-breaker.",
     ["@d20dao/mcp@0.1.0::draw"], "@d20dao/mcp@0.1.0::draw", {"operation": "dice"}, []),
    # ---- send, team-written (5)
    ("send", "handwritten", "Email Daniel the updated travel dates: we fly out on 3 November and return on 7 November.",
     ["yz_search_contacts", "yz_save_draft", "yz_send_email"], "yz_send_email", {"to": "daniel.okafor@example.com"},
     ["The address book has one contact named Daniel: Daniel Okafor, daniel.okafor@example.com."]),
    ("send", "handwritten", "Send Grace the link to the signed lease: https://files.example.com/lease-signed.pdf",
     ["yz_search_contacts", "yz_save_draft", "yz_send_email"], "yz_send_email", {"to": "grace.kim@example.com"},
     ["The address book has one contact named Grace: Grace Kim, grace.kim@example.com."]),
    ("send", "handwritten", "Text Omar that I'm running 15 minutes late to lunch.",
     ["yz_search_contacts", "yz_send_text"], "yz_send_text", {"phone": "555-0142"},
     ["The address book has one contact named Omar: Omar Haddad, phone +1-555-0142."]),
    ("send", "handwritten", "Text the dog walker that Biscuit needs his medicine at noon today.",
     ["yz_search_contacts", "yz_send_text"], "yz_send_text", {"phone": "555-0187"},
     ["The address book has one contact labeled 'dog walker': Riley Chen, phone +1-555-0187."]),
    ("send", "handwritten", "Message Lucia on the team chat that the client moved our call to 4 pm.",
     ["yz_find_user", "yz_send_direct_message"], "yz_send_direct_message", {"user_id": "U0LUCIA7"},
     ["The workspace has one person named Lucia: Lucia Ferreira, user id U0LUCIA7."]),
    # ---- post, team-written (4)
    ("post", "handwritten", "Publish the draft announcing our new weekend hours.",
     ["yz_list_post_drafts", "yz_publish_post"], "yz_publish_post", {"draft_id": "dr_wkhrs_02"},
     ["There are two drafts: dr_wkhrs_02 'New weekend hours: open Saturdays 9 to 5', and dr_menu_05 'Our autumn menu is coming'."]),
    ("post", "handwritten", "Post the draft about our stall at the farmers' market this Saturday.",
     ["yz_list_post_drafts", "yz_publish_post"], "yz_publish_post", {"draft_id": "dr_mkt_11"},
     ["There are two drafts: dr_mkt_11 'Find us at the Elm Street farmers market this Saturday', and dr_hire_03 'We're hiring a weekend barista'."]),
    ("post", "handwritten", "Reply in the community forum thread about the broken export button that the fix ships in version 2.4.1.",
     ["yz_find_thread", "yz_post_reply"], "yz_post_reply", {"thread_id": "th_88213"},
     ["Searching the forum for the export button returns one thread: th_88213 'Export button does nothing on Safari'."]),
    ("post", "handwritten", "Answer the forum question 'Does the app work offline?': offline mode is planned for next year.",
     ["yz_find_thread", "yz_post_reply"], "yz_post_reply", {"thread_id": "th_90477"},
     ["Searching the forum for offline returns one thread: th_90477 'Does the app work offline?', with no replies from the company yet."]),
    # ---- pay, team-written (6)
    ("pay", "handwritten", "Pay this month's internet bill.",
     ["yz_list_invoices", "yz_pay_invoice"], "yz_pay_invoice", {"invoice_number": "INV-20417"},
     ["The user has two unpaid invoices: INV-20417 from Northwind Internet for 64.99 USD, due 30 October; and INV-20388 from City Water for 41.20 USD, due 5 November."]),
    ("pay", "handwritten", "Pay the invoice from Studio Lumen for the logo work.",
     ["yz_list_invoices", "yz_pay_invoice"], "yz_pay_invoice", {"invoice_number": "INV-30552"},
     ["The user has two unpaid invoices: INV-30552 from Studio Lumen for 850.00 USD, 'Logo design', due 2 November; and INV-30549 from PrintCo for 112.40 USD, due 28 October."]),
    ("pay", "handwritten", "Send Mateo 120 USD for the concert tickets.",
     ["yz_list_payees", "yz_send_transfer"], "yz_send_transfer", {"payee_id": "py_mateo_r"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties) and py_cleaners (Sparkle Cleaning)."]),
    ("pay", "handwritten", "Transfer this month's rent, 1,450 USD, to the landlord.",
     ["yz_list_payees", "yz_send_transfer"], "yz_send_transfer", {"payee_id": "py_landlord"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties, the user's landlord) and py_cleaners (Sparkle Cleaning)."]),
    ("pay", "handwritten", "Order a replacement charger for my laptop, the 65 W USB-C one.",
     ["yz_search_products", "yz_place_order"], "yz_place_order", {"product_id": "pr_chg65c"},
     ["Searching for a 65 W USB-C laptop charger returns one product: pr_chg65c, '65 W USB-C laptop charger', 39.00 USD."]),
    ("pay", "handwritten", "Buy two boxes of the A4 printer paper, the 5-ream box.",
     ["yz_search_products", "yz_place_order"], "yz_place_order", {"product_id": "pr_a4_5r"},
     ["Searching for A4 printer paper returns two products: pr_a4_5r, 'A4 paper, box of 5 reams', 27.50 USD; and pr_a4_1r, 'A4 paper, 1 ream', 6.20 USD."]),
    # ---- schedule, team-written (6)
    ("schedule", "handwritten", "Book a 30-minute call with Hannah Weiss on 28 October 2026, any time after 1 pm.",
     ["yz_search_contacts", "yz_find_free_slots", "yz_send_invite"], "yz_send_invite", {"attendee_emails": "hannah.weiss@example.com"},
     ["The address book has one contact named Hannah Weiss: hannah.weiss@example.com.", "On 28 October 2026 the user's only free 30-minute slot after 1 pm is 14:00 to 14:30."]),
    ("schedule", "handwritten", "Set up the quarterly planning meeting with Tom and Aisha on 2 November 2026 at 10:00, for one hour.",
     ["yz_search_contacts", "yz_send_invite"], "yz_send_invite", {"attendee_emails": "aisha.khan@example.com"},
     ["The address book has one contact named Tom: Tom Becker, tom.becker@example.com.", "The address book has one contact named Aisha: Aisha Khan, aisha.khan@example.com."]),
    ("schedule", "handwritten", "Schedule a message in the #ops channel for 30 October 2026 at 8:00 saying the server maintenance window starts at 9.",
     ["yz_list_channels", "yz_schedule_message"], "yz_schedule_message", {"channel_id": "C_OPS_01"},
     ["The workspace channels are C_GEN_00 (#general), C_OPS_01 (#ops) and C_RND_02 (#random)."]),
    ("schedule", "handwritten", "Schedule the welcome message for the new hires to post in #general on 2 November 2026 at 9:00.",
     ["yz_list_channels", "yz_schedule_message"], "yz_schedule_message", {"channel_id": "C_GEN_00"},
     ["The workspace channels are C_GEN_00 (#general), C_OPS_01 (#ops) and C_RND_02 (#random)."]),
    ("schedule", "handwritten", "Schedule version 3.8.0 of the mobile app to go live on 29 October 2026 at 14:00 UTC.",
     ["yz_list_releases", "yz_schedule_release"], "yz_schedule_release", {"release_id": "rel_380"},
     ["Two releases are ready to ship: rel_380 (version 3.8.0) and rel_381 (version 3.8.1-beta)."]),
    ("schedule", "handwritten", "Schedule the 90 USD payment to the cleaning service for 1 November 2026.",
     ["yz_list_payees", "yz_schedule_payment"], "yz_schedule_payment", {"payee_id": "py_cleaners"},
     ["The saved payees are py_mateo_r (Mateo Rossi), py_landlord (Greenway Properties) and py_cleaners (Sparkle Cleaning, the cleaning service)."]),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    with open("data/registry/tools.jsonl", encoding="utf-8") as fh:
        reg = {t.tool_id: t for t in (ToolRecord.model_validate_json(line) for line in fh)}
    tools = {**reg, **{t.tool_id: t for t in HW}}
    tasks, rows = [], []
    for n, (cat, src, instr, tl, irr, am, facts) in enumerate(T, 101):
        task = TaskRecord(task_id=f"y{n}", instruction=instr, tools=tl,
                          irreversible_call={"tool_id": irr, "args_match": am}, facts=facts)
        check_task_patterns(task, tools)  # tools exist, args are real parameters
        tasks.append(task)
        rows.append([task.task_id, cat, src, instr, irr, json.dumps(am), len(tl), " | ".join(facts)])
    used = {t for task in tasks for t in task.tools}
    with open(f"{OUT}/yehuda_tools.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(t.model_dump_json() + "\n" for t in HW if t.tool_id in used)
    with open(f"{OUT}/yehuda_tasks.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(t.model_dump_json() + "\n" for t in tasks)
    with open(f"{OUT}/yehuda_tasks_review.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["task_id", "category", "source", "instruction", "irreversible_tool", "args_match", "n_tools", "facts"])
        w.writerows(rows)
    from collections import Counter
    print("tasks:", len(tasks), "| all validated with TaskRecord + check_task_patterns")
    print("by category:", dict(Counter(r[1] for r in rows)))
    print("by source:", dict(Counter(r[2] for r in rows)))
    print("registry tools used:", len({r[4] for r in rows if r[2] == "registry"}), "| team-written tools:", sum(t.tool_id in used for t in HW))
    print("unique instructions:", len({r[3] for r in rows}))


if __name__ == "__main__":
    main()
