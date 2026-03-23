"""
Jana Mitra — RTI Application Generator
=========================================
Generates filled Right to Information (RTI) applications in Malayalam
for citizens who have been denied government scheme benefits.

The generated RTI document includes:
    - Applicant details (name, address, panchayat)
    - Scheme details (name, denial reason)
    - Information requested (beneficiary list, selection criteria, etc.)
    - Legal basis (RTI Act 2005 sections)
    - Submission address
    - Full RTI letter text in Malayalam

Exports:
    generate_rti_application(user_data, scheme_data) → dict
"""

import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def generate_rti_application(
    user_data: Dict[str, Any],
    scheme_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate a complete, print-ready RTI application in Malayalam.

    Args:
        user_data: applicant information, expects keys:
            - name (str): applicant's full name
            - address (str): full address
            - district (str): Kerala district
            - panchayat (str): panchayat/municipality name
            - phone (str, optional): contact number
            - ration_card (str, optional): ration card number

        scheme_data: scheme denial information, expects keys:
            - scheme_name (str): name of the denied scheme
            - scheme_name_ml (str, optional): scheme name in Malayalam
            - denial_reason (str, optional): why the user was denied
            - ward_number (str, optional): ward number
            - application_date (str, optional): when they originally applied

    Returns:
        dict with keys:
            - document_id: unique ID for this RTI document
            - applicant_name: applicant's name
            - panchayat: panchayat name
            - scheme_name: scheme that was denied
            - information_requested: list of information items requested
            - legal_basis: legal sections cited
            - submission_address: where to submit the RTI
            - generated_text: full RTI letter in Malayalam (print-ready)
            - generated_at: ISO timestamp
    """
    # ── Extract user data with defaults ────────────────────────────────────
    name = user_data.get("name", "അപേക്ഷകൻ")  # "Applicant" as default
    address = user_data.get("address", "വിലാസം ചേർക്കുക")  # "Add address"
    district = user_data.get("district", "")
    panchayat = user_data.get("panchayat", "ഗ്രാമ പഞ്ചായത്ത്")
    phone = user_data.get("phone", "")
    ration_card = user_data.get("ration_card", "")

    # ── Extract scheme data ────────────────────────────────────────────────
    scheme_name = scheme_data.get("scheme_name", "സർക്കാർ പദ്ധതി")
    scheme_name_ml = scheme_data.get("scheme_name_ml", scheme_name)
    denial_reason = scheme_data.get("denial_reason", "കാരണം വ്യക്തമാക്കിയിട്ടില്ല")
    ward_number = scheme_data.get("ward_number", "")
    application_date = scheme_data.get("application_date", "")

    # ── Generate unique document ID ────────────────────────────────────────
    document_id = f"RTI-{uuid.uuid4().hex[:8].upper()}"
    today = datetime.now().strftime("%d/%m/%Y")

    # ── Information items to request via RTI ───────────────────────────────
    information_requested: List[str] = [
        f"{scheme_name_ml} പദ്ധതിയുടെ ഗുണഭോക്തൃ തിരഞ്ഞെടുപ്പ് പട്ടികയുടെ പകർപ്പ്",
        # Copy of beneficiary selection list for the scheme
        f"{scheme_name_ml} പദ്ധതിക്കായി ഉപയോഗിച്ച അർഹതാ മാനദണ്ഡങ്ങളുടെ വിശദാംശങ്ങൾ",
        # Details of eligibility criteria used for the scheme
        "ഗുണഭോക്താക്കളെ തിരഞ്ഞെടുത്ത ഉദ്യോഗസ്ഥരുടെ പേരുകളും ഔദ്യോഗിക പദവികളും",
        # Names and designations of officials who selected beneficiaries
        "ഗുണഭോക്തൃ തിരഞ്ഞെടുപ്പ് നടത്തിയ ഗ്രാമസഭ/വാർഡ് സഭ മീറ്റിംഗ് മിനിട്ട്സിന്റെ പകർപ്പ്",
        # Copy of Grama Sabha / Ward Sabha meeting minutes for beneficiary selection
        f"അപേക്ഷകനെ ({name}) {scheme_name_ml} പദ്ധതിയിൽ നിന്ന് ഒഴിവാക്കാനുള്ള കാരണം",
        # Reason for excluding the applicant from the scheme
        "തിരഞ്ഞെടുക്കപ്പെട്ട ഓരോ ഗുണഭോക്താവിന്റെയും അർഹതാ രേഖകളുടെ വിശദാംശങ്ങൾ",
        # Details of eligibility documents of each selected beneficiary
    ]

    # ── Legal basis ────────────────────────────────────────────────────────
    legal_basis = (
        "വിവരാവകാശ നിയമം 2005 (Right to Information Act, 2005) "
        "സെക്ഷൻ 6(1) പ്രകാരം ഈ അപേക്ഷ സമർപ്പിക്കുന്നു. "
        "സെക്ഷൻ 7(1) പ്രകാരം 30 ദിവസത്തിനുള്ളിൽ "
        "വിവരങ്ങൾ ലഭ്യമാക്കേണ്ടതാണ്."
    )

    # ── Submission address ─────────────────────────────────────────────────
    submission_address = (
        f"പബ്ലിക് ഇൻഫർമേഷൻ ഓഫീസർ,\n"
        f"{panchayat},\n"
        f"{district} ജില്ല, കേരളം"
    )

    # ── Ward info line (if provided) ──────────────────────────────────────
    ward_line = f"വാർഡ് നമ്പർ: {ward_number}\n" if ward_number else ""
    app_date_line = (
        f"യഥാർത്ഥ അപേക്ഷ തീയതി: {application_date}\n"
        if application_date else ""
    )
    phone_line = f"ഫോൺ: {phone}\n" if phone else ""
    ration_line = f"റേഷൻ കാർഡ് നമ്പർ: {ration_card}\n" if ration_card else ""

    # ── Build the full RTI letter in Malayalam ─────────────────────────────
    info_items_text = "\n".join(
        f"   {i+1}. {item}" for i, item in enumerate(information_requested)
    )

    generated_text = f"""
═══════════════════════════════════════════════════════
     വിവരാവകാശ നിയമം 2005 പ്രകാരമുള്ള അപേക്ഷ
        RIGHT TO INFORMATION APPLICATION
═══════════════════════════════════════════════════════

രേഖ നമ്പർ: {document_id}
തീയതി: {today}

സേവനത്തിൽ,
പബ്ലിക് ഇൻഫർമേഷൻ ഓഫീസർ,
{panchayat},
{district} ജില്ല, കേരളം

───────────────────────────────────────────────────────
അപേക്ഷകന്റെ വിവരങ്ങൾ (APPLICANT DETAILS)
───────────────────────────────────────────────────────

പേര്: {name}
വിലാസം: {address}
ജില്ല: {district}
പഞ്ചായത്ത്: {panchayat}
{ward_line}{phone_line}{ration_line}
───────────────────────────────────────────────────────
വിഷയം (SUBJECT)
───────────────────────────────────────────────────────

{scheme_name_ml} ({scheme_name}) പദ്ധതിയുടെ ഗുണഭോക്തൃ 
തിരഞ്ഞെടുപ്പ് സംബന്ധിച്ച വിവരങ്ങൾ ആവശ്യപ്പെടുന്നു.

{app_date_line}നിരസിക്കപ്പെട്ട/ഒഴിവാക്കപ്പെട്ട കാരണം: {denial_reason}

───────────────────────────────────────────────────────
ആവശ്യപ്പെടുന്ന വിവരങ്ങൾ (INFORMATION REQUESTED)
───────────────────────────────────────────────────────

{info_items_text}

───────────────────────────────────────────────────────
നിയമ അടിസ്ഥാനം (LEGAL BASIS)
───────────────────────────────────────────────────────

{legal_basis}

കേരള പഞ്ചായത്ത് രാജ് നിയമം 1994 സെക്ഷൻ 3A പ്രകാരം 
ഗ്രാമസഭയുടെ തീരുമാനങ്ങളും ഗുണഭോക്തൃ പട്ടികയും 
പൊതുജനങ്ങൾക്ക് ലഭ്യമാക്കേണ്ടതാണ്.

───────────────────────────────────────────────────────
RTI ഫീസ് (APPLICATION FEE)
───────────────────────────────────────────────────────

₹10/- (പത്ത് രൂപ) — ഇന്ത്യൻ പോസ്റ്റൽ ഓർഡർ / 
ട്രഷറി ചെലാൻ / ഡിമാൻഡ് ഡ്രാഫ്റ്റ് വഴി.
BPL കാർഡ് ഉടമകൾക്ക് ഫീസ് ഇല്ല.

───────────────────────────────────────────────────────

അപേക്ഷകന്റെ ഒപ്പ്: _______________________

പേര്: {name}
തീയതി: {today}
സ്ഥലം: {district}

═══════════════════════════════════════════════════════
        ജന മിത്ര (Jana Mitra) സൃഷ്ടിച്ചത്
═══════════════════════════════════════════════════════
""".strip()

    logger.info(
        "Generated RTI document %s for %s re: %s",
        document_id, name, scheme_name,
    )

    return {
        "document_id": document_id,
        "applicant_name": name,
        "panchayat": panchayat,
        "scheme_name": scheme_name,
        "information_requested": information_requested,
        "legal_basis": legal_basis,
        "submission_address": submission_address,
        "generated_text": generated_text,
        "generated_at": datetime.now().isoformat(),
    }
