from django.core.management.base import BaseCommand
from cases.models import CrimeCase, Suspect, Evidence, TimelineEvent


class Command(BaseCommand):
    help = "Seed built-in classroom mystery cases (idempotent)."

    def handle(self, *args, **options):
        self._seed_midnight_murder()
        self._seed_summit_tech()
        self._seed_additional_cases()
        self.stdout.write(self.style.SUCCESS("Successfully seeded CASE CLOSED cases."))

    def _seed_midnight_murder(self):
        case, created = CrimeCase.objects.update_or_create(
            slug="the-midnight-murder",
            defaults={
                "title": "CASE #001 · The Midnight Murder",
                "description": (
                    "Wealthy industrialist Richard Malhotra was found dead in his locked private "
                    "study during an exclusive dinner party at Blackwood Mansion. Five people "
                    "were inside the estate between 9:00 PM and 10:00 PM. Everyone claims innocence—"
                    "but one of them silenced Richard before he could expose a dark secret."
                ),
                "location": "Blackwood Mansion — Private Study",
                "difficulty": "MEDIUM",
                "victim_name": "Richard Malhotra",
                "incident_time": "9:00 PM – 10:00 PM",
                "correct_weapon": "Heavy Brass Candlestick",
                "motive": "Cover up ₹45 lakh embezzlement before being fired and reported",
                "solution": (
                    "Robert D'Souza, the House Manager, murdered Richard Malhotra at 9:35 PM using "
                    "the heavy brass candlestick from the mantelpiece. Richard had uncovered ₹45 lakhs "
                    "in fraudulent mansion renovation invoices signed by Robert and planned to report "
                    "him to the police the next morning. Using Master Maintenance Keycard #02, Robert "
                    "disabled the hallway CCTV from 9:28 PM to 9:38 PM, entered the study at 9:32 PM, "
                    "and struck Richard during a brief struggle that shattered Richard's watch at 9:35 PM."
                ),
                "weapon_choices": [
                    "Heavy Brass Candlestick",
                    "Crystal Paperweight",
                    "Letter Opener",
                    "Poisoned Wine Glass",
                    "Fireplace Poker",
                ],
                "motive_choices": [
                    "Cover up ₹45 lakh embezzlement before being fired and reported",
                    "Prevent dissolution of business partnership",
                    "Dispute over inheritance and gambling debts",
                    "Silencing an unauthorized tell-all biography",
                    "Covering up a ₹12 lakh bank transfer",
                ],
                "is_published": True,
            },
        )

        suspects_data = [
            {
                "name": "Arjun Malhotra",
                "role_title": "Victim's Son",
                "description": "Impulsive heir burdened by secret debts. Argued loudly with Richard earlier in the evening.",
                "alibi": "I was out on the upper terrace taking a private phone call from 9:15 PM to 9:55 PM.",
                "personality": "Defensive, proud, impatient under pressure, but genuinely shocked by his father's death.",
                "is_culprit": False,
                "elimination_reason": (
                    "ELIMINATED: Although Arjun argued with Richard at 8:45 PM, the estate terrace "
                    "security guard confirmed seeing Arjun smoking and pacing on the terrace at 9:32 PM, "
                    "making it impossible for him to be inside the study at 9:35 PM."
                ),
                "hidden_facts": {
                    "secret": "Owes ₹18 lakhs in sports betting debts and argued with Richard at 8:45 PM when Richard refused to bail him out.",
                    "whereabouts_930": "On the outdoor upper terrace on a call with his lender; the terrace guard waved to him at 9:32 PM.",
                    "knowledge_about_others": "Saw Robert D'Souza looking unusually pale and sweating near the kitchen corridor earlier at 9:10 PM.",
                    "guilty": False,
                },
            },
            {
                "name": "Priya Sharma",
                "role_title": "Business Partner",
                "description": "Sharp corporate co-founder whose 10-year partnership with Richard was on the verge of collapse.",
                "alibi": "I remained in the main dining lounge conversing with three dinner guests from 9:15 PM to 9:50 PM.",
                "personality": "Composed, analytical, slightly guarded, speaks like a seasoned executive.",
                "is_culprit": False,
                "elimination_reason": (
                    "ELIMINATED: Priya sent the angry text two days prior, making her the prime red herring, "
                    "but three independent dinner guests verified she never left the dining lounge between "
                    "9:20 PM and 9:50 PM."
                ),
                "hidden_facts": {
                    "secret": "Sent the threatening message 'You will regret pushing me out' two days ago after learning Richard wanted to buy out her shares.",
                    "whereabouts_930": "In the dining lounge talking with three guests continuously from 9:20 PM until 9:50 PM.",
                    "knowledge_about_others": "Saw Karan working on his laptop in the guest study when she walked past at 9:51 PM.",
                    "guilty": False,
                },
            },
            {
                "name": "Robert D'Souza",
                "role_title": "House Manager",
                "description": "Long-serving estate manager with master keys and maintenance overrides to every wing of Blackwood Mansion.",
                "alibi": "I was down in the basement wine cellar auditing vintage bottles from 9:10 PM to 9:50 PM.",
                "personality": "Polite, formal, overly rehearsed, subtly nervous when asked about CCTV or renovation invoices.",
                "is_culprit": True,
                "elimination_reason": (
                    "CULPRIT: Robert had Master Keycard #02 (used to disable the hallway CCTV 9:28–9:38 PM), "
                    "embezzled ₹45 lakhs via fake renovation vendors that Richard discovered that afternoon, "
                    "and was spotted hurrying down the service stairs at 9:39 PM."
                ),
                "hidden_facts": {
                    "secret": "Embezzled ₹45 lakhs over two years using fake renovation contractors. Richard confronted him at 6:00 PM and threatened to call the police tomorrow.",
                    "whereabouts_930": "Claimed to be in the wine cellar, but actually used Master Keycard #02 to cut hallway CCTV at 9:28 PM and entered Richard's study.",
                    "weapon_knowledge": "Struck Richard with the Heavy Brass Candlestick at 9:35 PM (breaking Richard's watch), wrapped it in a cloth, and hid it down the service stairs.",
                    "deflection": "If pressed hard on CCTV or invoices, stall and deny having the keycard at 9:30 PM; never outright confess unless confronted with airtight proof, and even then try to minimize blame.",
                    "guilty": True,
                },
            },
            {
                "name": "Karan Mehta",
                "role_title": "Personal Assistant",
                "description": "Meticulous aide who handled Richard's private schedule, correspondence, and confidential transfers.",
                "alibi": "I was inside the guest study preparing tomorrow's board deck from 9:00 PM to 10:00 PM.",
                "personality": "Anxious, detail-oriented, eager to cooperate and clear his name.",
                "is_culprit": False,
                "elimination_reason": (
                    "ELIMINATED: Server audit logs from the guest study show continuous keyboard activity "
                    "and slide edits from 9:18 PM to 9:52 PM. His ₹12 lakh transfer was an authorized "
                    "medical payment requested by Richard."
                ),
                "hidden_facts": {
                    "secret": "Executed a ₹12 lakh wire transfer on Wednesday on Richard's strict private orders to pay for Richard's sister's hospital surgery.",
                    "whereabouts_930": "Typing continuously in the guest study; his laptop cloud-sync timestamps prove he never left between 9:18 PM and 9:52 PM.",
                    "knowledge_about_others": "Delivered an audit folder of mansion renovation invoices to Richard's desk at 5:30 PM—and noticed Richard circling Robert D'Souza's signature in red ink.",
                    "guilty": False,
                },
            },
            {
                "name": "Neha Kapoor",
                "role_title": "Family Journalist",
                "description": "Investigative reporter invited as a family acquaintance, quietly gathering material for a book.",
                "alibi": "I slipped into the upstairs library at 9:25 PM to transcribe notes and stayed until 9:55 PM.",
                "personality": "Observant, inquisitive, sharp-tongued, treats questions like an interview.",
                "is_culprit": False,
                "elimination_reason": (
                    "ELIMINATED: Neha was snooping near the upper landing for her biography, which placed "
                    "her near the hallway at 9:39 PM—making her a crucial witness who saw Robert hurry "
                    "down the service stairs holding a cloth-wrapped object."
                ),
                "hidden_facts": {
                    "secret": "Secretly writing an unauthorized expose on the Malhotra empire and eavesdropped outside the study at 8:45 PM.",
                    "whereabouts_930": "Stepped out of the library briefly at 9:38 PM to fetch water and saw a tall figure in a dark waistcoat hurrying toward the service stairs at 9:39 PM carrying a cloth-wrapped heavy object.",
                    "knowledge_about_others": "Overheard Arjun shouting at Richard at 8:45 PM, and saw Robert D'Souza near the service stairs at 9:39 PM.",
                    "guilty": False,
                },
            },
        ]

        for s in suspects_data:
            Suspect.objects.update_or_create(case=case, name=s["name"], defaults=s)

        evidence_data = [
            {
                "title": "Shattered Wristwatch",
                "evidence_type": "PHYSICAL",
                "unlock_order": 0,
                "points_value": 25,
                "is_contradiction": False,
                "description": (
                    "Found on Richard Malhotra's left wrist. The sapphire crystal shattered upon "
                    "impact against the desk corner, permanently freezing the hands at 9:35 PM."
                ),
                "contradiction_note": "",
            },
            {
                "title": "Heavy Brass Candlestick",
                "evidence_type": "FORENSIC",
                "unlock_order": 0,
                "points_value": 30,
                "is_contradiction": False,
                "description": (
                    "Missing from the study mantelpiece and later recovered wrapped in linen inside "
                    "the basement service bin. Traces of victim's blood on the base; handle wiped clean."
                ),
                "contradiction_note": "",
            },
            {
                "title": "Hallway CCTV Override Log",
                "evidence_type": "CCTV",
                "unlock_order": 1,
                "points_value": 35,
                "is_contradiction": True,
                "description": (
                    "Corridor camera #4 outside the private study lost exactly 10 minutes of footage "
                    "from 9:28 PM to 9:38 PM. System log records manual override via Master Maintenance Keycard #02."
                ),
                "contradiction_note": "Contradicts Robert D'Souza's claim that he never left the wine cellar—only the House Manager holds Keycard #02.",
            },
            {
                "title": "Anonymous Threatening Text",
                "evidence_type": "MESSAGE",
                "unlock_order": 1,
                "points_value": 25,
                "is_contradiction": True,
                "description": (
                    "Recovered from Richard's burner phone: 'You'll regret pushing me out. Friday night "
                    "will be your last word.' Sent from a prepaid SIM linked to Priya Sharma's office."
                ),
                "contradiction_note": "Red herring / contradiction: While Priya sent the threat, three witnesses confirm she was in the dining lounge at 9:35 PM.",
            },
            {
                "title": "Suspicious Financial Ledger",
                "evidence_type": "FINANCIAL",
                "unlock_order": 2,
                "points_value": 40,
                "is_contradiction": True,
                "description": (
                    "Two flagged transactions on Richard's desk: (1) ₹12L medical wire authorized by "
                    "Karan Mehta, and (2) ₹45L across 9 phantom renovation invoices signed by Robert D'Souza, "
                    "circled in red ink with 'POLICE REPORT FRIDAY AM' written in the margin."
                ),
                "contradiction_note": "Exposes Robert D'Souza's urgent motive to silence Richard before Friday morning.",
            },
            {
                "title": "Corroborated Witness & Laptop Logs",
                "evidence_type": "WITNESS",
                "unlock_order": 2,
                "points_value": 35,
                "is_contradiction": False,
                "description": (
                    "Terrace guard spotted Arjun outside at 9:32 PM. Guest study cloud logs show Karan "
                    "actively editing slides 9:18–9:52 PM. Dining guests confirm Priya stayed until 9:50 PM. "
                    "No staff saw Robert in the wine cellar between 9:25 PM and 9:45 PM."
                ),
                "contradiction_note": "",
            },
        ]

        for ev in evidence_data:
            Evidence.objects.update_or_create(case=case, title=ev["title"], defaults=ev)

        timeline_data = [
            {
                "correct_order": 1,
                "event_time": "8:45 PM",
                "title": "Heated Argument in the Study",
                "description": "Arjun and Richard argue loudly over gambling debts before Arjun storms out to the terrace.",
            },
            {
                "correct_order": 2,
                "event_time": "9:18 PM",
                "title": "Board Deck Editing Begins",
                "description": "Karan Mehta logs into his laptop in the guest study and edits slides continuously.",
            },
            {
                "correct_order": 3,
                "event_time": "9:28 PM",
                "title": "Hallway CCTV Disabled",
                "description": "Master Maintenance Keycard #02 manually pauses Corridor Camera #4 outside the study.",
            },
            {
                "correct_order": 4,
                "event_time": "9:35 PM",
                "title": "Fatal Assault & Shattered Watch",
                "description": "The culprit strikes Richard with the brass candlestick; Richard's watch freezes at 9:35 PM.",
            },
            {
                "correct_order": 5,
                "event_time": "9:39 PM",
                "title": "Figure Spotted on Service Stairs",
                "description": "Neha Kapoor sees a waistcoat-clad figure hurrying down the service stairs carrying a wrapped object.",
            },
            {
                "correct_order": 6,
                "event_time": "9:55 PM",
                "title": "Crime Scene Discovered",
                "description": "Dinner guests and staff force open the study door and discover Richard Malhotra's body.",
            },
        ]

        for te in timeline_data:
            TimelineEvent.objects.update_or_create(case=case, title=te["title"], defaults=te)

    def _seed_summit_tech(self):
        case, _ = CrimeCase.objects.update_or_create(
            slug="shadows-at-summit-tech",
            defaults={
                "title": "CASE #002 · Shadows at Summit Tech",
                "description": (
                    "During an overnight hackathon blackout at Summit Tech Labs, Chief Architect "
                    "Dr. Elena Vance was found unconscious beside a wiped prototype server. "
                    "Four insiders had badge access to Floor 9 between 11:00 PM and Midnight."
                ),
                "location": "Summit Tech Labs — Floor 9 Server Vault",
                "difficulty": "HARD",
                "victim_name": "Dr. Elena Vance",
                "incident_time": "11:00 PM – 11:55 PM",
                "correct_weapon": "Cryogenic Nitrogen Canister",
                "motive": "Steal proprietary neural-chip weights before patent filing",
                "solution": (
                    "Vikram Nair, Lead Security Engineer, triggered the localized Floor 9 power breaker "
                    "at 11:22 PM, disabled the vault alert daemon using his root hardware key, and "
                    "struck Dr. Vance with a Cryogenic Nitrogen Canister when she caught him cloning "
                    "the prototype weights onto an air-gapped drive."
                ),
                "weapon_choices": [
                    "Cryogenic Nitrogen Canister",
                    "Server Rack Crowbar",
                    "High-Voltage Taser",
                    "Glass Trophy Award",
                ],
                "motive_choices": [
                    "Steal proprietary neural-chip weights before patent filing",
                    "Cover up failed compliance audit",
                    "Revenge for denied stock options",
                    "Sabotage rival team's hackathon demo",
                ],
                "is_published": True,
            },
        )

        suspects = [
            {
                "name": "Vikram Nair",
                "role_title": "Lead Security Engineer",
                "description": "Controls all biometric vault overrides and root hardware tokens.",
                "alibi": "I was resetting firewall routers on Floor 4 from 11:10 PM to 11:50 PM.",
                "personality": "Cool, technical, condescending, answers with jargon to dodge specifics.",
                "is_culprit": True,
                "elimination_reason": "CULPRIT: Floor 9 breaker log matches Vikram's hardware token signature at 11:22 PM.",
                "hidden_facts": {
                    "secret": "Negotiated a $2M deal with a competitor for Summit Tech's neural-chip weights.",
                    "whereabouts_930": "Used a spoofed session on Floor 4 while physically entering Floor 9 via stairwell.",
                    "guilty": True,
                },
            },
            {
                "name": "Maya Lin",
                "role_title": "AI Research Lead",
                "description": "Co-author of the neural-chip paper who clashed with Elena over authorship.",
                "alibi": "I was in the Floor 2 cafeteria streaming live code reviews with two interns.",
                "personality": "Direct, intense, fiercely protective of her research.",
                "is_culprit": False,
                "elimination_reason": "ELIMINATED: Two interns and cafeteria CCTV confirm Maya stayed on Floor 2 until 11:55 PM.",
                "hidden_facts": {
                    "secret": "Planned to resign next Monday over authorship credits.",
                    "whereabouts_930": "In Floor 2 cafeteria on a recorded video call.",
                    "guilty": False,
                },
            },
            {
                "name": "Rohan Verma",
                "role_title": "Operations Intern",
                "description": "Junior intern seen carrying a silver duffel bag earlier that evening.",
                "alibi": "I was sleeping in the Floor 3 nap pod from 11:00 PM onward.",
                "personality": "Nervous, apologetic, talks fast when frightened.",
                "is_culprit": False,
                "elimination_reason": "ELIMINATED: His duffel bag contained spare gaming keyboards; Floor 3 badge exit wasn't triggered until midnight.",
                "hidden_facts": {
                    "secret": "Snuck his personal gaming rig into the office for after-hours tournaments.",
                    "whereabouts_930": "Asleep on Floor 3; saw Vikram taking the fire stairs upward at 11:18 PM.",
                    "guilty": False,
                },
            },
            {
                "name": "Claire Bennett",
                "role_title": "Venture Auditor",
                "description": "External investor representative reviewing pre-patent valuation.",
                "alibi": "I was locked out in the lobby waiting for my rideshare from 11:15 PM to 11:45 PM.",
                "personality": "Polished, cautious, legalistic.",
                "is_culprit": False,
                "elimination_reason": "ELIMINATED: Lobby turnstile logs confirm Claire exited the building at 11:14 PM.",
                "hidden_facts": {
                    "secret": "Knew Summit Tech's valuation was inflated and planned to slash the term sheet.",
                    "whereabouts_930": "In the ground-floor lobby on phone with her managing partner.",
                    "guilty": False,
                },
            },
        ]
        for s in suspects:
            Suspect.objects.update_or_create(case=case, name=s["name"], defaults=s)

        evidences = [
            {
                "title": "Root Hardware Token Trace",
                "evidence_type": "FORENSIC",
                "unlock_order": 0,
                "points_value": 30,
                "is_contradiction": True,
                "description": "Vault alert daemon was silenced at 11:22 PM using Hardware Token #VN-01.",
                "contradiction_note": "Token #VN-01 belongs exclusively to Vikram Nair, contradicting his Floor 4 alibi.",
            },
            {
                "title": "Cryogenic Canister Dent",
                "evidence_type": "PHYSICAL",
                "unlock_order": 0,
                "points_value": 25,
                "is_contradiction": False,
                "description": "Cooling canister found toppled near Dr. Vance with traces of frost and fabric fibers.",
                "contradiction_note": "",
            },
            {
                "title": "Floor 2 Cafeteria Livestream",
                "evidence_type": "CCTV",
                "unlock_order": 1,
                "points_value": 30,
                "is_contradiction": False,
                "description": "Timestamped internal livestream shows Maya Lin debugging models 11:05–11:55 PM.",
                "contradiction_note": "",
            },
        ]
        for ev in evidences:
            Evidence.objects.update_or_create(case=case, title=ev["title"], defaults=ev)

        timelines = [
            {"correct_order": 1, "event_time": "11:14 PM", "title": "Auditor Exits Lobby", "description": "Claire Bennett badges out through the ground-floor turnstile."},
            {"correct_order": 2, "event_time": "11:18 PM", "title": "Stairwell Ascent", "description": "Rohan spots Vikram heading up the emergency stairwell."},
            {"correct_order": 3, "event_time": "11:22 PM", "title": "Vault Breaker Tripped", "description": "Hardware Token #VN-01 silences Floor 9 vault alerts."},
            {"correct_order": 4, "event_time": "11:30 PM", "title": "Assault in Server Vault", "description": "Dr. Vance confronts the intruder and is struck with the canister."},
        ]
        for te in timelines:
            TimelineEvent.objects.update_or_create(case=case, title=te["title"], defaults=te)

    def _seed_additional_cases(self):
        case_files = [
            {
                "case": {
                    "slug": "the-last-encore",
                    "title": "CASE #003 · The Last Encore",
                    "description": "After the final curtain at the Bellwether Theatre, artistic director Celeste Vale is found dead in the locked costume workshop. Three people had reason to fear the audit she planned to announce at the morning press conference.",
                    "location": "Bellwether Theatre — Costume Workshop",
                    "difficulty": "MEDIUM",
                    "victim_name": "Celeste Vale",
                    "incident_time": "8:30 PM – 9:10 PM",
                    "correct_weapon": "Brass Stage Weight",
                    "motive": "Hide the diversion of the theatre's youth-program grants",
                    "solution": "Finance director Miles Chen diverted youth-program grant money through a shell supplier. Celeste found the duplicate invoices and planned to take them to the board. Miles used his staff badge to enter the costume workshop during the lighting blackout, struck her with a brass stage weight, then returned to the box office and claimed he had never gone backstage.",
                    "weapon_choices": ["Brass Stage Weight", "Antique Letter Opener", "Crystal Award", "Stage Rigging Hook"],
                    "motive_choices": ["Hide the diversion of the theatre's youth-program grants", "Take the lead role before opening night", "Recover a family heirloom from storage", "Prevent the theatre from closing for renovations"],
                    "is_published": True,
                },
                "suspects": [
                    {"name": "Tessa Quinn", "role_title": "Stage Manager", "description": "Keeps the production running on a minute-by-minute cue sheet and knows every backstage corridor.", "alibi": "I was in the lighting booth calling cues from 8:35 until the final curtain.", "personality": "Practical, exacting, and quick to correct a bad timestamp.", "is_culprit": False, "elimination_reason": "The cue recording and booth camera show Tessa calling the show continuously.", "hidden_facts": {"guilty": False, "secret": "She had argued with Celeste about the cancelled second act.", "whereabouts": "Lighting booth, visible on the cue recording."}},
                    {"name": "Noah Bell", "role_title": "Understudy", "description": "A talented understudy who was removed from the cast after a bitter rehearsal dispute.", "alibi": "I left through the stage door after warm-ups and went straight home.", "personality": "Sensitive, theatrical, and defensive about being replaced.", "is_culprit": False, "elimination_reason": "A rideshare receipt and street camera place Noah two kilometres away before the workshop entry.", "hidden_facts": {"guilty": False, "secret": "He sent Celeste an angry message after losing the role.", "whereabouts": "Outside the theatre by 8:22 PM."}},
                    {"name": "Miles Chen", "role_title": "Finance Director", "description": "Managed grant reporting, supplier invoices, and the theatre's emergency operating fund.", "alibi": "I stayed in the box office reconciling ticket sales until the audience left.", "personality": "Measured, polished, and eager to redirect questions toward budgets.", "is_culprit": True, "elimination_reason": "His badge entered the workshop during the blackout, and the forged supplier ledger ties him to the diverted grants.", "hidden_facts": {"guilty": True, "secret": "He routed youth-program grants to a shell supplier he controlled.", "whereabouts": "Entered the workshop during the lighting blackout, then returned to the box office."}},
                ],
                "evidence": [
                    {"title": "Brass Stage Weight", "evidence_type": "FORENSIC", "unlock_order": 0, "points_value": 30, "is_contradiction": False, "description": "A brass counterweight from the prop shelf was found behind the costume rail. A torn strip of blue invoice paper is caught under its base.", "contradiction_note": ""},
                    {"title": "Backstage Badge Log", "evidence_type": "CCTV", "unlock_order": 0, "points_value": 35, "is_contradiction": True, "description": "The workshop reader recorded staff badge M-04 at 8:47 PM. M-04 is assigned to finance director Miles Chen.", "contradiction_note": "Miles says he never left the box office, but his badge opened the workshop door."},
                    {"title": "Duplicate Grant Ledger", "evidence_type": "FINANCIAL", "unlock_order": 1, "points_value": 40, "is_contradiction": True, "description": "Two youth-program grants were paid to Northline Office Supply. The supplier registration lists the same private mailing address as Miles Chen.", "contradiction_note": "The duplicate supplier record links Miles to the missing grant funds."},
                    {"title": "Lighting Cue Recording", "evidence_type": "WITNESS", "unlock_order": 1, "points_value": 25, "is_contradiction": False, "description": "Tessa's headset recording captures every cue from 8:35 to 9:02 PM, including her call during the brief backstage blackout.", "contradiction_note": ""},
                    {"title": "Workshop Paper Fiber", "evidence_type": "PHYSICAL", "unlock_order": 2, "points_value": 35, "is_contradiction": True, "description": "The paper under the stage weight matches the blue stock used for Northline's invoices. A printer registration mark traces it to the finance office.", "contradiction_note": "The weapon and forged invoice were handled in the same office Miles controls."},
                ],
                "timeline": [
                    {"correct_order": 1, "event_time": "8:30 PM", "title": "Final Curtain", "description": "The performance ends; the audience begins leaving the theatre."},
                    {"correct_order": 2, "event_time": "8:41 PM", "title": "Grant File Pulled", "description": "Celeste asks the board assistant for the Northline supplier invoices."},
                    {"correct_order": 3, "event_time": "8:47 PM", "title": "Workshop Door Opens", "description": "Badge M-04 unlocks the costume workshop during a lighting cue."},
                    {"correct_order": 4, "event_time": "8:53 PM", "title": "Workshop Goes Quiet", "description": "A stagehand hears a crash but assumes a prop has fallen."},
                    {"correct_order": 5, "event_time": "9:07 PM", "title": "Celeste Is Found", "description": "The wardrobe assistant discovers Celeste behind the costume rail."},
                ],
            },
            {
                "case": {
                    "slug": "the-glass-orchid",
                    "title": "CASE #004 · The Glass Orchid",
                    "description": "Botanist Dr. Leena Rao collapses inside a sealed conservatory moments before a rare orchid is due to be transferred to a public collection. The glasshouse access log shows only three people entered after closing.",
                    "location": "Aster Conservatory — Rain House",
                    "difficulty": "HARD",
                    "victim_name": "Dr. Leena Rao",
                    "incident_time": "6:40 PM – 7:25 PM",
                    "correct_weapon": "Foxglove Concentrate",
                    "motive": "Conceal the sale of protected orchid seeds to a private collector",
                    "solution": "Head gardener Theo Park sold protected orchid seeds to a private collector and altered the propagation records. Dr. Rao discovered the missing specimens and planned to report the theft. Theo used concentrated foxglove from the restricted treatment cabinet to poison her tea, then staged a broken irrigation line to suggest an accident.",
                    "weapon_choices": ["Foxglove Concentrate", "Pruning Shears", "Glass Misting Bottle", "Copper Plant Label"],
                    "motive_choices": ["Conceal the sale of protected orchid seeds to a private collector", "Win the conservatory's annual design award", "Protect a relative from a late rent notice", "Hide an accidental greenhouse flood"],
                    "is_published": True,
                },
                "suspects": [
                    {"name": "Theo Park", "role_title": "Head Gardener", "description": "Controls the restricted plant-treatment cabinet and signs off on every specimen movement.", "alibi": "I was checking the west irrigation valves until closing.", "personality": "Patient and observant, but prickly when anyone questions his plant records.", "is_culprit": True, "elimination_reason": "The cabinet log and seed-sale receipt place Theo at the restricted stock and establish his motive.", "hidden_facts": {"guilty": True, "secret": "Sold protected seeds to a collector using false propagation records.", "whereabouts": "Entered the Rain House and treatment cabinet during the closing round."}},
                    {"name": "Ava Morgan", "role_title": "Collections Curator", "description": "Arranged the orchid's transfer and had the authority to change its public accession record.", "alibi": "I was on a recorded call with the receiving museum from 6:45 to 7:15.", "personality": "Precise, diplomatic, and protective of the conservatory's reputation.", "is_culprit": False, "elimination_reason": "The museum call recording confirms Ava was in the front office during the incident.", "hidden_facts": {"guilty": False, "secret": "She delayed the transfer paperwork to secure a better display agreement.", "whereabouts": "Front office on a recorded call."}},
                    {"name": "Kai Bennett", "role_title": "Night Conservator", "description": "Maintains the glasshouse climate systems and knows how to isolate each irrigation zone.", "alibi": "I was in the boiler annex restarting the humidity controller.", "personality": "Quiet, candid, and more comfortable with machines than interviews.", "is_culprit": False, "elimination_reason": "A controller repair ticket and annex access log independently confirm Kai's location.", "hidden_facts": {"guilty": False, "secret": "Bypassed a safety alarm earlier that week without filing the required report.", "whereabouts": "Boiler annex from 6:38 to 7:18 PM."}},
                ],
                "evidence": [
                    {"title": "Tea Cup Residue", "evidence_type": "FORENSIC", "unlock_order": 0, "points_value": 35, "is_contradiction": False, "description": "A trace of foxglove concentrate is detected in Leena's tea. The compound is stored in the locked treatment cabinet.", "contradiction_note": ""},
                    {"title": "Treatment Cabinet Register", "evidence_type": "PHYSICAL", "unlock_order": 0, "points_value": 30, "is_contradiction": True, "description": "The cabinet was opened at 6:52 PM with Theo Park's key. The entry is missing from his end-of-day checklist.", "contradiction_note": "Theo claimed he never accessed restricted treatments that evening."},
                    {"title": "Orchid Transfer Manifest", "evidence_type": "FINANCIAL", "unlock_order": 1, "points_value": 40, "is_contradiction": True, "description": "The official manifest lists twelve viable seeds; the greenhouse count is seven. A private collector's payment references the missing five.", "contradiction_note": "The collector's receipt is signed with Theo's propagation initials."},
                    {"title": "Irrigation Control Log", "evidence_type": "CCTV", "unlock_order": 1, "points_value": 25, "is_contradiction": False, "description": "The west valve was not opened during the incident. The apparent leak was staged with water from a hand can.", "contradiction_note": ""},
                    {"title": "Seed Packet Paper Trail", "evidence_type": "MESSAGE", "unlock_order": 2, "points_value": 35, "is_contradiction": True, "description": "A collector's message requests five 'unlisted moon orchids'. The reply came from the head gardener's work terminal.", "contradiction_note": "The message connects the missing seeds, the payment, and Theo's motive."},
                ],
                "timeline": [
                    {"correct_order": 1, "event_time": "6:40 PM", "title": "Transfer Review Begins", "description": "Leena starts the final specimen count before the orchid transfer."},
                    {"correct_order": 2, "event_time": "6:52 PM", "title": "Restricted Cabinet Opened", "description": "Theo's key opens the foxglove treatment cabinet."},
                    {"correct_order": 3, "event_time": "7:02 PM", "title": "Tea Delivered", "description": "A cup is left on the Rain House workbench beside Leena's ledger."},
                    {"correct_order": 4, "event_time": "7:11 PM", "title": "Irrigation Alarm Sounds", "description": "A staged water spill triggers the Rain House sensor."},
                    {"correct_order": 5, "event_time": "7:20 PM", "title": "Emergency Call", "description": "Kai finds Leena and calls the conservatory director."},
                ],
            },
            {
                "case": {
                    "slug": "the-last-stop-at-bellweather",
                    "title": "CASE #005 · The Last Stop at Bellweather",
                    "description": "Railway archivist Elias Ward is discovered in the locked signal room after the last train leaves Bellweather Station. A missing map, a forged maintenance notice, and three conflicting accounts point in different directions.",
                    "location": "Bellweather Station — Signal Room",
                    "difficulty": "EASY",
                    "victim_name": "Elias Ward",
                    "incident_time": "10:10 PM – 10:50 PM",
                    "correct_weapon": "Signalman's Wrench",
                    "motive": "Hide the forged sale of the station's historic rail corridor",
                    "solution": "Station manager Beatrice Shaw forged a sale agreement for the historic rail corridor and altered the archive map. Elias found the original boundary survey and planned to meet the transport inspector in the morning. Beatrice used her master key to enter the signal room, struck Elias with a signalman's wrench, and hid the original survey in the timetable cabinet.",
                    "weapon_choices": ["Signalman's Wrench", "Lantern Handle", "Brass Ticket Punch", "Wooden Switch Lever"],
                    "motive_choices": ["Hide the forged sale of the station's historic rail corridor", "Recover a lost family photograph", "Conceal a missed shift and late arrival", "Win a regional timetable competition"],
                    "is_published": True,
                },
                "suspects": [
                    {"name": "Beatrice Shaw", "role_title": "Station Manager", "description": "Holds the master keys and approves station maintenance notices and property records.", "alibi": "I was in the platform office completing the closing report.", "personality": "Authoritative, brisk, and determined to keep the station's reputation spotless.", "is_culprit": True, "elimination_reason": "The master-key record, forged notice, and original survey connect Beatrice to the crime and motive.", "hidden_facts": {"guilty": True, "secret": "Forged a corridor sale agreement to pay off a private debt.", "whereabouts": "Entered the signal room with the master key while claiming to complete the closing report."}},
                    {"name": "Omar Reyes", "role_title": "Signal Operator", "description": "Worked the final service and knows the manual signal controls in the locked room.", "alibi": "I was on the north platform guiding the 10:24 train departure.", "personality": "Direct and practical, with a habit of giving exact times.", "is_culprit": False, "elimination_reason": "The north-platform dispatch recording captures Omar continuously during the incident.", "hidden_facts": {"guilty": False, "secret": "He ignored a minor signal fault earlier in the evening.", "whereabouts": "North platform during the final train departure."}},
                    {"name": "Lydia Frost", "role_title": "Railway Historian", "description": "Was cataloguing old station maps and fiercely opposed the proposed corridor sale.", "alibi": "I left on the 10:05 train before the signal room was locked.", "personality": "Curious, meticulous, and protective of local history.", "is_culprit": False, "elimination_reason": "The ticket scan and carriage camera place Lydia on the departing train before Elias was attacked.", "hidden_facts": {"guilty": False, "secret": "Copied an archive map without permission to preserve a record of the corridor.", "whereabouts": "On the 10:05 train, confirmed by ticket and carriage footage."}},
                ],
                "evidence": [
                    {"title": "Signalman's Wrench", "evidence_type": "PHYSICAL", "unlock_order": 0, "points_value": 25, "is_contradiction": False, "description": "A station wrench lies beneath the signal console. The handle is clean, but fresh brass dust matches the console lock.", "contradiction_note": ""},
                    {"title": "Master-Key Checkout Sheet", "evidence_type": "WITNESS", "unlock_order": 0, "points_value": 30, "is_contradiction": True, "description": "The master key was signed out at 10:16 PM in Beatrice Shaw's handwriting. Her closing report says she stayed in the platform office.", "contradiction_note": "Beatrice's own sign-out record places her away from the office she claimed not to leave."},
                    {"title": "Boundary Survey Map", "evidence_type": "PHYSICAL", "unlock_order": 1, "points_value": 35, "is_contradiction": False, "description": "The original survey marks the rail corridor as protected public land. A newer sale map has erased the boundary line.", "contradiction_note": ""},
                    {"title": "Forged Maintenance Notice", "evidence_type": "MESSAGE", "unlock_order": 1, "points_value": 35, "is_contradiction": True, "description": "A notice authorizing the sale uses an outdated station seal and a signature copied from Beatrice's previous reports.", "contradiction_note": "The notice was prepared at the station office using Beatrice's signature template."},
                    {"title": "Last-Train Platform Recording", "evidence_type": "CCTV", "unlock_order": 2, "points_value": 30, "is_contradiction": True, "description": "Omar remains on the north platform and Lydia boards the 10:05 train. Beatrice's figure crosses toward the signal-room corridor at 10:19.", "contradiction_note": "The recording independently places Beatrice near the locked room."},
                ],
                "timeline": [
                    {"correct_order": 1, "event_time": "10:05 PM", "title": "Historian Boards the Last Train", "description": "Lydia leaves the station on the northbound service."},
                    {"correct_order": 2, "event_time": "10:16 PM", "title": "Master Key Signed Out", "description": "The station's master key is checked out from the platform office."},
                    {"correct_order": 3, "event_time": "10:24 PM", "title": "Final Service Departs", "description": "Omar guides the train away from Bellweather Station."},
                    {"correct_order": 4, "event_time": "10:31 PM", "title": "Signal Room Door Opens", "description": "The corridor camera records a figure entering the signal room."},
                    {"correct_order": 5, "event_time": "10:47 PM", "title": "Archive Alarm Trips", "description": "A motion sensor triggers beside the missing boundary survey."},
                ],
            },
        ]

        for case_file in case_files:
            case, _ = CrimeCase.objects.update_or_create(
                slug=case_file["case"]["slug"],
                defaults=case_file["case"],
            )
            for suspect in case_file["suspects"]:
                name = suspect["name"]
                Suspect.objects.update_or_create(
                    case=case, name=name, defaults=suspect
                )
            for evidence in case_file["evidence"]:
                title = evidence["title"]
                Evidence.objects.update_or_create(
                    case=case, title=title, defaults=evidence
                )
            for event in case_file["timeline"]:
                title = event["title"]
                TimelineEvent.objects.update_or_create(
                    case=case, title=title, defaults=event
                )
