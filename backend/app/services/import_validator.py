from typing import List, Dict


class ImportValidator:
    """Validate parsed question items and assign parse_status.

    Rules:
    - question_text must be non-empty
    - must have at least 2 options
    - option labels should be single uppercase letters
    """

    @staticmethod
    def validate_item(item: Dict) -> Dict:
        # normalize
        q = dict(item)
        qtext = (q.get("question_text") or "").strip()
        opts = q.get("options") or []
        errors = []
        # normalize option labels
        new_opts = []
        for o in opts:
            lab = str(o.get("option_label") or "").strip().upper()
            if lab and len(lab) > 1:
                lab = lab[0]
            new_opts.append({"option_label": lab, "option_text": o.get("option_text")})
        q["options"] = new_opts

        if not qtext or len(new_opts) < 2:
            q["parse_status"] = "invalid"
            if not qtext:
                errors.append("Question text is missing.")
            if len(new_opts) < 2:
                errors.append("At least two answer options are required.")
        else:
            # leave as pending for human review; can be auto-approved later if high confidence
            q["parse_status"] = q.get("parse_status") or "pending"

        # normalize correct option
        corr = q.get("correct_option") or ""
        if isinstance(corr, str) and corr:
            corr = corr.strip().upper()
            # if string contains a letter choice like Choice "B" or 'C', try to extract A-D
            import re
            m = re.search(r"\b([A-D])\b", corr)
            if m:
                corr = m.group(1)
            else:
                if len(corr) > 1:
                    corr = corr[0]
        # if still empty, attempt to extract from explanation text
        if not corr:
            expl = str(q.get("explanation") or "")
            import re
            m2 = re.search(r"Choice[^A-D]*([A-D])", expl, re.IGNORECASE)
            if m2:
                corr = m2.group(1).upper()

        q["correct_option"] = corr
        q["parse_error"] = "; ".join(errors) if errors else None

        return q

    @staticmethod
    def validate_items(items: List[Dict]) -> List[Dict]:
        return [ImportValidator.validate_item(i) for i in items]
