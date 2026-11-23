"""Cechy phishingowe - Milena.

Zakres: cechy nr 136-200 z docs/ProjektDzikieWilki.xlsx (65 funkcji).

Kazda funkcja przyjmuje JEDEN rekord maila (dict z kluczami: sender, receiver,
date, subject, body, urls, label) i zwraca int 0/1 (1 = cecha wystepuje).
Nazwa funkcji = nazwa kolumny w results/features.csv.
Funkcje musza byc czyste (bez efektow ubocznych). Zostaw `return` w
narzuconym formacie - zmieniaj tylko logike wyznaczajaca `value`.
"""
import re


def _text(email: dict) -> str:
    """Temat + tresc maila, male litery."""
    return f"{email.get('subject', '')} {email.get('body', '')}".lower()


def _match(text: str, patterns: list) -> int:
    """1 jesli ktorykolwiek wzorzec regex pasuje do `text`, inaczej 0."""
    return int(any(re.search(p, text) for p in patterns))


# Czasowniki logowania i "obiekty" czesto uzywane we wzorcach.
LOGIN = r"(?:log ?in|log ?on|sign ?in|sign ?on|authenticat\w*|verify your (?:identity|account))"
W = r"[^.!?\n]{0,60}"  # luzny odstep w obrebie jednego zdania


def _login_then(text: str, objects: str) -> int:
    """Wezwanie do logowania w poblizu wskazanego obiektu (w obu kolejnosciach)."""
    return _match(text, [rf"\b{LOGIN}\b{W}\b(?:{objects})\b", rf"\b(?:{objects})\b{W}\b{LOGIN}\b"])


def refund_eligibility_notice(email: dict) -> int:
    """Refund Eligibility Notice. Przyklad: "You qualify for a refund."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:you|your)\b{W}\b(?:qualif\w+|eligible|entitled)\b{W}\brefund".replace("{W}", W),
        r"\brefund\b{W}\b(?:eligib\w+|pending|available|approved|waiting)\b".replace("{W}", W),
        r"\beligible (?:for|to receive) (?:a |your )?(?:tax )?refund",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def overpayment_refund_scam(email: dict) -> int:
    """Overpayment Refund Scam. Przyklad: "We accidentally charged you twice."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:accidentally|mistakenly|erroneously|incorrectly)\b{W}\b(?:charged|billed|debited|overcharged)\b".replace("{W}", W),
        r"\b(?:charged|billed|paid) (?:you )?(?:twice|double)\b",
        r"\b(?:over-?payment|over-?charge[d]?|duplicate (?:payment|charge))\b",
        r"\bpaid (?:too much|more than)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def prize_distribution_notice(email: dict) -> int:
    """Prize Distribution Notice. Przyklad: "Arrange delivery of your prize."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:claim|collect|receive|redeem|deliver\w*|arrange|release)\b{W}\b(?:prize|winnings|lottery|jackpot)\b".replace("{W}", W),
        r"\b(?:prize|winnings|award)\b{W}\b(?:delivery|distribution|payout|claim|release)\b".replace("{W}", W),
        r"\byou (?:have )?(?:won|are (?:the )?(?:a )?winner)\b",
        r"\b(?:lottery|sweepstake|draw)\b{W}\bwinner\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def free_vacation_offer(email: dict) -> int:
    """Free Vacation Offer. Przyklad: "Claim your free holiday package."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bfree\b{W}\b(?:vacation|holiday|cruise|getaway|trip|resort|stay)\b".replace("{W}", W),
        r"\b(?:vacation|holiday|cruise|trip)\b{W}\b(?:for free|free of charge|win|won|prize)\b".replace("{W}", W),
        r"\b(?:win|won|claim)\b{W}\b(?:vacation|holiday|cruise|all-inclusive)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def travel_voucher_scam(email: dict) -> int:
    """Travel Voucher Scam. Przyklad: "Redeem your travel voucher."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:travel|flight|airline|hotel|vacation|holiday)\b{W}\b(?:voucher|coupon|gift card|certificate)\b".replace("{W}", W),
        r"\b(?:redeem|claim|use)\b{W}\b(?:voucher|coupon)\b{W}\b(?:travel|flight|hotel|trip)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def airline_compensation_scam(email: dict) -> int:
    """Airline Compensation Scam. Przyklad: "You are entitled to compensation."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:flight|airline|airways|delay\w*|cancel\w*|overbook\w*)\b{W}\bcompensation\b".replace("{W}", W),
        r"\bcompensation\b{W}\b(?:flight|airline|delay\w*|cancel\w*|overbook\w*)\b".replace("{W}", W),
        r"\bentitled to (?:a |your )?(?:compensation|refund)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def fake_hotel_refund(email: dict) -> int:
    """Fake Hotel Refund. Przyklad: "We owe you a hotel booking refund."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:hotel|booking|reservation|accommodation)\b{W}\brefund\b".replace("{W}", W),
        r"\brefund\b{W}\b(?:hotel|booking|reservation|accommodation)\b".replace("{W}", W),
        r"\bwe owe you\b{W}\b(?:refund|money|payment)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def shipping_fee_request(email: dict) -> int:
    """Shipping Fee Request. Przyklad: "Pay a small shipping fee."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:pay|payment of|remit|send)\b{W}\b(?:shipping|delivery|handling|postage|courier)\b{W}\b(?:fee|fees|cost|charge|charges)\b".replace("{W}", W),
        r"\b(?:shipping|delivery|handling|postage)\b (?:fee|charge|cost)s?\b{W}\b(?:required|due|unpaid|pay|outstanding)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def customs_fee_scam(email: dict) -> int:
    """Customs Fee Scam. Przyklad: "Your package requires customs payment."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bcustoms\b{W}\b(?:fee|fees|payment|duty|duties|tax|clearance|charge)\b".replace("{W}", W),
        r"\b(?:import|clearance) (?:duty|duties|tax|fee)s?\b",
        r"\b(?:pay|payment)\b{W}\bcustoms\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def warehouse_holding_scam(email: dict) -> int:
    """Warehouse Holding Scam. Przyklad: "Your package is being held."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:package|parcel|shipment|consignment|delivery|cargo)\b{W}\b(?:is |are |has been |was )?(?:being )?(?:held|on hold|detained|withheld|stuck|stored)\b".replace("{W}", W),
        r"\b(?:held|stored|detained)\b{W}\b(?:at|in)\b{W}\b(?:warehouse|depot|facility|customs)\b".replace("{W}", W),
        r"\bwarehouse\b{W}\b(?:fee|storage|hold)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def package_redelivery_request(email: dict) -> int:
    """Package Redelivery Request. Przyklad: "Confirm delivery details."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:confirm|update|provide|schedule|reschedule|verify)\b{W}\b(?:delivery|redelivery|shipping)\b{W}\b(?:details|date|information|address|time|slot)?".replace("{W}", W),
        r"\bre-?deliver\w*\b",
        r"\b(?:delivery|redelivery) (?:attempt|appointment)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def address_confirmation_request(email: dict) -> int:
    """Address Confirmation Request. Przyklad: "Verify your shipping address."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:verify|confirm|update|validate|re-?enter|provide)\b{W}\b(?:shipping|delivery|billing|home|mailing|your)\b{W}\baddress\b".replace("{W}", W),
        r"\baddress\b{W}\b(?:incomplete|invalid|incorrect|missing|needs? (?:to be )?(?:confirmed|verified|updated))\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def fake_delivery_failure(email: dict) -> int:
    """Fake Delivery Failure. Przyklad: "Delivery failed due to unpaid fees.t."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bdelivery\b{W}\b(?:failed|unsuccessful|failure|attempt failed|could not be (?:completed|made))\b".replace("{W}", W),
        r"\b(?:failed|unable|unsuccessful|couldn'?t|could not)\b{W}\bdeliver\w*\b".replace("{W}", W),
        r"\b(?:package|parcel)\b{W}\b(?:could not|couldn'?t|cannot|can'?t|unable to)\b{W}\bdeliver".replace("{W}", W),
        r"\bmissed (?:a )?delivery\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def scholarship_scam(email: dict) -> int:
    """Scholarship Scam. Przyklad: "Claim your approved scholarship."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bscholarship\b{W}\b(?:approved|award\w*|grant\w*|claim\w*|selected|won|eligible|winner)\b".replace("{W}", W),
        r"\b(?:claim|apply for|awarded|selected for|receive)\b{W}\b(?:scholarship|bursary|student grant)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def research_participation_reward(email: dict) -> int:
    """Research Participation Reward. Przyklad: "Receive money for participation."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:paid|earn|receive|get)\b{W}\b(?:survey|study|research|questionnaire|focus group|experiment)\b".replace("{W}", W),
        r"\b(?:survey|study|research|questionnaire|focus group)\b{W}\b(?:participation|participants?)\b{W}\b(?:reward|paid|compensat\w+|money|\$|payment)".replace("{W}", W),
        r"\b(?:money|cash|reward|payment)\b{W}\b(?:for|in exchange for)\b{W}\b(?:participat\w+|completing|taking)\b{W}\b(?:survey|study|research)?".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def fake_payroll_update(email: dict) -> int:
    """Fake Payroll Update. Przyklad: "Update payroll information immediately."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:update|confirm|verify|review|change)\b{W}\bpayroll\b".replace("{W}", W),
        r"\bpayroll\b{W}\b(?:update|information|details|record|portal|system|error|issue)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def salary_adjustment_notice(email: dict) -> int:
    """Salary Adjustment Notice. Przyklad: "Confirm your salary details."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:salary|wage|pay ?rise|pay ?raise|compensation package|pay ?grade)\b{W}\b(?:adjust\w*|increase|change|review|update|revision|details|raise)\b".replace("{W}", W),
        r"\b(?:adjust\w*|increase|raise|revised|review|confirm|update)\b{W}\b(?:salary|wage|pay)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def direct_deposit_update(email: dict) -> int:
    """Direct Deposit Update. Przyklad: "Update your banking information."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bdirect deposit\b",
        r"\b(?:update|confirm|verify|change|provide)\b{W}\b(?:bank(?:ing)?|account|payment) (?:information|details|info|account)\b".replace("{W}", W),
        r"\b(?:routing|account) number\b{W}\b(?:update|confirm|verify|provide)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def expense_reimbursement_scam(email: dict) -> int:
    """Expense Reimbursement Scam. Przyklad: "Claim your reimbursement."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:reimburs\w+)\b",
        r"\bexpense\b{W}\b(?:report|claim|refund|approval)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def tax_document_request(email: dict) -> int:
    """Tax Document Request. Przyklad: "Upload tax-related documents."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:upload|submit|send|provide|attach|complete|file)\b{W}\b(?:tax|w-?2|w-?8|w-?9|1099|irs|vat)\b".replace("{W}", W),
        r"\b(?:tax|irs|hmrc)\b{W}\b(?:document\w*|form\w*|return|refund|statement|notice)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def insurance_claim_scam(email: dict) -> int:
    """Insurance Claim Scam. Przyklad: "Your claim has been approved."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:insurance )?claim\b{W}\b(?:has been |was |is )?(?:approved|accepted|processed|ready|pending|filed)\b".replace("{W}", W),
        r"\binsurance\b{W}\bclaim\b".replace("{W}", W),
        r"\bclaim (?:number|reference|id)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def insurance_refund_scam(email: dict) -> int:
    """Insurance Refund Scam. Przyklad: "Collect your insurance refund."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\binsurance\b{W}\b(?:refund|rebate|reimburs\w+|overpay\w*|premium (?:refund|return))\b".replace("{W}", W),
        r"\b(?:refund|rebate)\b{W}\b(?:insurance|premium|policy)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def medical_benefit_scam(email: dict) -> int:
    """Medical Benefit Scam. Przyklad: "Claim your healthcare benefit."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:health ?care|medical|medicare|medicaid|health|dental)\b{W}\b(?:benefits?|subsid\w+|coverage|reimburs\w+|plan|claim)\b".replace("{W}", W),
        r"\b(?:claim|activate|enroll|eligible)\b{W}\b(?:health ?care|medical|medicare|medicaid)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def fake_pension_notice(email: dict) -> int:
    """Fake Pension Notice. Przyklad: "Confirm retirement payment details."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:pension|retirement|annuity|401\(?k\)?)\b{W}\b(?:payment|fund|benefit|plan|account|details|statement|payout|notice)\b".replace("{W}", W),
        r"\b(?:confirm|verify|update|claim)\b{W}\b(?:pension|retirement)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def fake_social_security_notice(email: dict) -> int:
    """Fake Social Security Notice. Przyklad: "Verify social security information."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bsocial security\b",
        r"\b(?:ssn|national insurance|nin)\b{W}\b(?:number|verify|confirm|suspend\w*)?".replace("{W}", W) + r"(?=.*\b(?:verify|confirm|update|suspend\w*|provide)\b)",
        r"\bssa\b{W}\b(?:account|benefit|notice)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def legal_action_threat(email: dict) -> int:
    """Legal Action Threat. Przyklad: "Legal proceedings will begin soon."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\blegal (?:action|proceedings?|consequences|measures|steps)\b",
        r"\b(?:take|taking|pursue|file|initiate|face)\b{W}\b(?:legal|court|lawsuit|litigation|prosecution)\b".replace("{W}", W),
        r"\b(?:sue you|lawsuit|prosecuted|criminal charges|arrest warrant)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def court_notice_scam(email: dict) -> int:
    """Court Notice Scam. Przyklad: "Review the attached legal notice."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:court|legal|summons|subpoena|judicial)\b{W}\b(?:notice|summons|order|hearing|document\w*|case|appearance|subpoena)\b".replace("{W}", W),
        r"\b(?:appear|appearance) (?:in|before|at)\b{W}\bcourt\b".replace("{W}", W),
        r"\bcase (?:number|no\.?)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def copyright_violation_claim(email: dict) -> int:
    """Copyright Violation Claim. Przyklad: "Your account violated copyright laws."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bcopyright\b{W}\b(?:violat\w+|infring\w+|claim|complaint|notice|breach)\b".replace("{W}", W),
        r"\b(?:violat\w+|infring\w+)\b{W}\bcopyright\b".replace("{W}", W),
        r"\bdmca\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def compliance_audit_request(email: dict) -> int:
    """Compliance Audit Request. Przyklad: "Provide required documentation."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bcompliance\b{W}\b(?:audit|review|check|documentation|department|team|officer)\b".replace("{W}", W),
        r"\b(?:provide|submit|send|supply)\b{W}\b(?:required|requested|supporting|necessary)\b{W}\b(?:documentation|documents|records|paperwork)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def policy_violation_warning(email: dict) -> int:
    """Policy Violation Warning. Przyklad: "Your account violated company policy."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:violat\w+|breach\w*|infring\w+|against)\b{W}\b(?:our |the |company |terms|policy|policies|guidelines|rules|terms of service|tos)\b".replace("{W}", W),
        r"\b(?:policy|terms|guidelines)\b{W}\b(?:violation|breach)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def identity_theft_warning(email: dict) -> int:
    """Identity Theft Warning. Przyklad: "Your identity may have been stolen."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bidentity\b{W}\b(?:theft|stolen|fraud|compromised|misuse|at risk)\b".replace("{W}", W),
        r"\b(?:stolen|steal|compromised|misused)\b{W}\b(?:identity|personal information)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def data_breach_alert(email: dict) -> int:
    """Data Breach Alert. Przyklad: "Your information was exposed."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:data|security|account|privacy) (?:breach|leak|incident|compromise)\b",
        r"\b(?:information|data|password|credentials|details)\b{W}\b(?:was|were|has been|have been|may have been)\b{W}\b(?:exposed|leaked|stolen|compromised|breached|hacked)\b".replace("{W}", W),
        r"\bhacked\b|\bbreached\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def privacy_violation_notice(email: dict) -> int:
    """Privacy Violation Notice. Przyklad: "Immediate action is needed."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bprivacy\b{W}\b(?:violation|breach|issue|policy|concern|alert|notice|risk)\b".replace("{W}", W),
        r"\bimmediate action\b{W}\b(?:needed|required|necessary)\b".replace("{W}", W),
        r"\b(?:action|response) (?:is )?(?:needed|required) immediately\b",
        r"\bunauthori[sz]ed (?:access|use|disclosure)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def regulatory_compliance_request(email: dict) -> int:
    """Regulatory Compliance Request. Przyklad: "Submit verification documents."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:regulat\w+|kyc|aml|know your customer|anti-money laundering|gdpr|sec|fca|finra)\b{W}\b(?:compliance|requirement|verification|documents?|regulation|authority)\b".replace("{W}", W),
        r"\b(?:submit|upload|send|provide)\b{W}\b(?:verification|identification|identity|kyc)\b{W}\b(?:documents?|papers|forms?|proof)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def financial_audit_notification(email: dict) -> int:
    """Financial Audit Notification. Przyklad: "Your account requires audit review."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:financial|tax|account|bank|accounting)\b{W}\baudit\b".replace("{W}", W),
        r"\baudit\b{W}\b(?:review|notice|notification|request|selected|flag\w*)\b".replace("{W}", W),
        r"\b(?:selected|chosen|flagged) for (?:an? )?(?:audit|review)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def vendor_verification_request(email: dict) -> int:
    """Vendor Verification Request. Przyklad: "Confirm supplier information."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:vendor|supplier|contractor)\b{W}\b(?:verification|information|details|registration|onboarding|record|portal|account|profile)\b".replace("{W}", W),
        r"\b(?:confirm|verify|update|validate)\b{W}\b(?:vendor|supplier)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def procurement_request(email: dict) -> int:
    """Procurement Request. Przyklad: "Review the attached purchase order."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bpurchase order\b",
        r"\b(?:request for (?:quotation|quote|proposal)|rfq|rfp)\b",
        r"\bprocurement\b",
        r"\b(?:po|p\.o\.) (?:number|no\.?|#)",
        r"\b(?:review|see|find)\b{W}\battached\b{W}\b(?:order|quotation|quote|invoice)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def vip_membership_offer(email: dict) -> int:
    """VIP Membership Offer. Przyklad: "Activate exclusive membership access."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:vip|exclusive|premium|elite|platinum|gold)\b{W}\b(?:membership|member|access|club|status|offer)\b".replace("{W}", W),
        r"\b(?:activate|claim|upgrade|unlock|join)\b{W}\b(?:membership|vip|exclusive access)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def electricity_account_verification(email: dict) -> int:
    """Electricity Account Verification. Przyklad: "Confirm account ownership."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:electric\w*|power|energy|utility|utilities)\b{W}\b(?:account|bill|provider|company|service|supplier|meter)\b{W}\b(?:verif\w+|confirm\w*|ownership|suspend\w*|update|overdue|disconnect\w*)?".replace("{W}", W) + r"(?=.*\b(?:verif\w+|confirm\w*|ownership|suspend\w*|update|overdue|disconnect\w*)\b)",
        r"\b(?:confirm|verify)\b{W}\baccount ownership\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def gas_service_payment_reminder(email: dict) -> int:
    """Gas Service Payment Reminder. Przyklad: "Pay overdue balance."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bgas\b{W}\b(?:bill|service|account|payment|supplier|company|utility)\b".replace("{W}", W),
        r"\b(?:pay|settle|clear)\b{W}\b(?:overdue|outstanding|unpaid|past due)\b{W}\b(?:balance|bill|amount|invoice|payment)\b".replace("{W}", W),
        r"\b(?:overdue|past due|outstanding)\b{W}\b(?:balance|bill)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def internet_provider_notice(email: dict) -> int:
    """Internet Provider Notice. Przyklad: "Verify account to restore service."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:internet|broadband|isp|wi-?fi|fiber|fibre|cable)\b{W}\b(?:service|account|provider|bill|subscription|connection|plan)\b".replace("{W}", W),
        r"\brestore\b{W}\b(?:service|internet|connection|access)\b".replace("{W}", W),
        r"\b(?:service|internet|connection)\b{W}\b(?:suspended|disconnected|interrupted|terminated|disabled)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def mobile_carrier_alert(email: dict) -> int:
    """Mobile Carrier Alert. Przyklad: "Confirm mobile account information."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:mobile|cell(?:ular)?|phone|sim|wireless|carrier)\b{W}\b(?:account|plan|service|bill|number|subscription|provider|operator|information)\b".replace("{W}", W),
        r"\b(?:verizon|at&t|t-mobile|vodafone|orange|o2|ee|sprint)\b{W}\b(?:account|bill|service|customer)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def streaming_service_suspension(email: dict) -> int:
    """Streaming Service Suspension. Przyklad: "Update payment details."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:netflix|spotify|hulu|disney\+?|hbo|prime video|youtube|apple tv|deezer|streaming)\b{W}\b(?:account|subscription|membership|service|payment|billing)\b".replace("{W}", W),
        r"\b(?:subscription|membership|account)\b{W}\b(?:suspended|on hold|expired|cancell?ed|paused)\b".replace("{W}", W) + r"(?=.*\b(?:payment|billing|netflix|spotify|stream\w*)\b)",
        r"\b(?:update|fix|confirm)\b{W}\b(?:payment|billing)\b{W}\b(?:details|method|information)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def gaming_account_warning(email: dict) -> int:
    """Gaming Account Warning. Przyklad: "Your account is under review."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:steam|xbox|playstation|psn|nintendo|epic games|roblox|fortnite|blizzard|battle\.net|minecraft|riot|gaming|game)\b{W}\b(?:account|profile|login)\b{W}\b(?:ban\w*|suspend\w*|review|locked|restrict\w*|warning|violat\w+|compromised)?".replace("{W}", W) + r"(?=.*\b(?:ban\w*|suspend\w*|under review|locked|restrict\w*|warning|violat\w+|compromised)\b)",
        r"\baccount\b{W}\b(?:is |has been |was )?(?:under review|banned|flagged)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def reward_points_expiration(email: dict) -> int:
    """Reward Points Expiration. Przyklad: "Redeem points before expiry."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:reward|loyalty|bonus|cash ?back|miles)\b{W}\b(?:points?|miles)?{W}\b(?:expir\w+|will expire|about to expire)\b".replace("{W}", W),
        r"\b(?:redeem|use|claim)\b{W}\b(?:points|rewards|miles)\b{W}\b(?:before|prior to)\b{W}\b(?:expir\w+|deadline|they expire)\b".replace("{W}", W),
        r"\bpoints\b{W}\b(?:expir\w+|will be lost)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def disaster_survivor_impersonation(email: dict) -> int:
    """Disaster Survivor Impersonation. Przyklad: "I lost everything during the earthquake and urgently need support."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:lost|destroyed|damaged)\b{W}\b(?:everything|my home|my house|all)\b{W}\b(?:earthquake|flood\w*|hurricane|tsunami|tornado|fire|war|disaster|storm|typhoon|cyclone)\b".replace("{W}", W),
        r"\b(?:survivor|victim)\b{W}\b(?:earthquake|flood\w*|hurricane|tsunami|tornado|disaster|war|storm)\b".replace("{W}", W),
        r"\b(?:earthquake|flood\w*|hurricane|tsunami|tornado|disaster|war|storm)\b{W}\b(?:urgently|desperately)?{W}\b(?:need|help|support|donat\w+|assist\w*)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def login_required_before_donation(email: dict) -> int:
    """Login Required Before Donation. Przyklad: "Log in before making a donation."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"donat\w+|contribut\w+|charity|give|giving")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_view_message(email: dict) -> int:
    """Login Required To View Message. Przyklad: "Please sign in to read the full message."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"messages?|read|view the (?:full )?(?:message|email|content)|secure (?:message|email)|voicemail|fax")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_open_attachment(email: dict) -> int:
    """Login Required To Open Attachment. Przyklad: "Sign in before downloading the file."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"attachments?|download\w*|files?|open")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_view_invoice(email: dict) -> int:
    """Login Required To View Invoice. Przyklad: "Log in to access your invoice."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"invoices?|bills?|receipts?|statements?|payment (?:details|confirmation)")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_access_shared_file(email: dict) -> int:
    """Login Required To Access Shared File. Przyklad: "Authenticate to view the document."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"documents?|shared (?:file|folder|document)|docs?|spreadsheet|pdf|onedrive|sharepoint|dropbox|google drive")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_view_package_information(email: dict) -> int:
    """Login Required To View Package Information. Przyklad: "Sign in to track your package."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"track\w*|packages?|parcels?|shipments?|deliver\w+|order status")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_receive_refund(email: dict) -> int:
    """Login Required To Receive Refund. Przyklad: "Authenticate to receive your refund."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"refunds?|reimbursement|payment|payout|funds|rebate")
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_confirm_identity(email: dict) -> int:
    """Login Required To Confirm Identity. Przyklad: "Log in to verify your account."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:log ?in|sign ?in|authenticat\w*)\b{W}\b(?:verify|confirm|validate)\b{W}\b(?:your )?(?:identity|account|profile|ownership)\b".replace("{W}", W),
        r"\b(?:verify|confirm|validate)\b{W}\b(?:your )?(?:identity|account|ownership)\b{W}\b(?:by |through |via )?(?:log\w* ?in|sign\w* ?in|authenticat\w*)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def login_required_to_update_information(email: dict) -> int:
    """Login Required To Update Information. Przyklad: "Sign in to update details."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"update\w*|(?:account |personal |contact |billing |profile )?(?:details|information|info|profile|settings|records?)")
    return int(value)  # format zwrotu: 0 lub 1


def microsoft_credential_harvesting(email: dict) -> int:
    """Microsoft Credential Harvesting. Przyklad: "Log in with your Microsoft account."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"microsoft|office ?365|o365|outlook|onedrive|sharepoint|windows live|hotmail|azure|live\.com")
    return int(value)  # format zwrotu: 0 lub 1


def google_credential_harvesting(email: dict) -> int:
    """Google Credential Harvesting. Przyklad: "Sign in with Google to continue."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"google|gmail|g ?suite|google drive|google docs|google account")
    return int(value)  # format zwrotu: 0 lub 1


def facebook_credential_harvesting(email: dict) -> int:
    """Facebook Credential Harvesting. Przyklad: "Authenticate using Facebook credentials."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"facebook|fb|meta|messenger")
    return int(value)  # format zwrotu: 0 lub 1


def instagram_credential_harvesting(email: dict) -> int:
    """Instagram Credential Harvesting. Przyklad: "Log in using Instagram."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"instagram|insta|ig")
    return int(value)  # format zwrotu: 0 lub 1


def linkedin_credential_harvesting(email: dict) -> int:
    """LinkedIn Credential Harvesting. Przyklad: "Sign in to verify your profile."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\blinkedin\b",
        rf"\b{LOGIN}\b{W}\b(?:verify|confirm|update)\b{W}\b(?:your )?(?:profile|connections?|network)\b",
    ])
    return int(value)  # format zwrotu: 0 lub 1


def bank_credential_harvesting(email: dict) -> int:
    """Bank Credential Harvesting. Przyklad: "Log in with your online banking credentials."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"(?:online )?banking|bank(?: account| credentials| details)?|credit card|debit card|atm|pin|paypal|wells ?fargo|chase|citibank|hsbc|barclays|santander")
    return int(value)  # format zwrotu: 0 lub 1


def university_credential_harvesting(email: dict) -> int:
    """University Credential Harvesting. Przyklad: "Sign in with your student account."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _login_then(text, r"student|university|college|campus|school|alumni|faculty|\.edu|moodle|blackboard|canvas")
    return int(value)  # format zwrotu: 0 lub 1


def corporate_credential_harvesting(email: dict) -> int:
    """Corporate Credential Harvesting. Przyklad: "Use your company credentials."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:use|enter|provide|with|using)\b{W}\b(?:your )?(?:company|corporate|work|employee|enterprise|organi[sz]ation|business|network|domain)\b{W}\b(?:credentials|login|password|account|id|username)\b".replace("{W}", W),
        r"\b(?:company|corporate|employee|enterprise|intranet|vpn|network)\b{W}\b(?:portal|login|credentials|password|account)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def email_credential_harvesting(email: dict) -> int:
    """Email Credential Harvesting. Przyklad: "Enter your mailbox password."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\b(?:enter|provide|confirm|verify|type|re-?enter|update|send)\b{W}\b(?:your )?(?:e-?mail|mailbox|webmail|mail)\b{W}\b(?:password|credentials|login|account|username)\b".replace("{W}", W),
        r"\b(?:e-?mail|mailbox|webmail)\b{W}\b(?:password|credentials)\b{W}\b(?:expire\w*|reset|verify|confirm|update|required)\b".replace("{W}", W),
        r"\b(?:mailbox|e-?mail account|inbox)\b{W}\b(?:full|quota|suspended|deactivated|will be closed|expired)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


def sso_credential_harvesting(email: dict) -> int:
    """SSO Credential Harvesting. Przyklad: "Authenticate through Single Sign-On."

    Zwraca 1 jesli cecha wystepuje w mailu, inaczej 0.
    """
    text = _text(email)
    value = _match(text, [
        r"\bsingle[ -]sign[ -]?on\b",
        r"\bsso\b",
        r"\b(?:okta|onelogin|duo|auth0|adfs|saml|ping ?identity)\b{W}\b(?:login|sign ?in|authenticat\w*|portal|verification)\b".replace("{W}", W),
    ])
    return int(value)  # format zwrotu: 0 lub 1


FEATURES = {
    name: fn
    for name, fn in list(globals().items())
    if callable(fn) and getattr(fn, "__module__", None) == __name__ and not name.startswith("_")
}
