"""Conversation engine. Code decides routing, severity, priority, case creation and every statement about money; the optional model only proposes."""
from __future__ import annotations

import os

import re
import time
from dataclasses import dataclass, field
from datetime import datetime

from . import i18n, privacy
from .cases import CaseStore
from .composer import render_answer, verify, violations
from .datapack.loader import DataPack
from .i18n import chips, pick, prose, rupees, t
from .llm import propose
from .lookup import PortalLookup, SimulatedLookup
from .notify import send
from .retrieval import CODE, Index, stem, words
from .router import Route, route
from .rules import category_scores, severity_hits

I = re.I
HUMAN = re.compile(r"\b(kisi shakhs se baat|insan se baat|human|real person|agent|representative|call me|someone (?:to )?call|(?:talk|speak|chat) (?:to|with) (?:a |an |some |the |your )?(?:real |live )?(?:person|someone|manager|supervisor|staff|team|support)|(?:need|want|get me|give me|connect me (?:to|with)|put me through to) (?:a |an |some |the )?(?:real |live )?(?:person|someone|human|manager|supervisor|representative|staff member)|(?:raise|log|open|create|email|send me)(?: me)? (?:a |the )?(?:ticket|case|complaint))\b|کسی فرد|انسان سے|ایجنٹ سے", I)
NEGATED = re.compile(r"\b(don'?t|do not|dont|no need|not want|won'?t|without|never|no thanks?)\b[^.?!]{0,30}\b(talk|speak|person|human|agent|ticket|case|complaint|call)", I)
NOT_HELPED = re.compile(r"\b(no|hal nahi hua|masla hal nahi|abhi bhi nahi|(?:did not|didn'?t|does not|doesn'?t|do not|don'?t) (?:help|work|solve|fix)|not (?:helpful|working|solved|fixed)|still (?:failing|stuck|not|the same|happening|broken)|same (?:problem|issue|error)|nothing (?:changed|happened)|isse hal nahi|kaam nahi kiya)\b|حل نہیں|نہیں ہوا|اب بھی", I)
ORDINAL = re.compile(r"^\s*(?:the\s+)?(?:(first|1st|1|one|pehla|pehli|پہلا|پہلی)|(second|2nd|2|two|dusra|dosra|dusri|دوسرا|دوسری)|(third|3rd|3|three|teesra|teesri|تیسرا|تیسری))(?:\s+one)?\s*[.!]?\s*$", I)
FRUSTRATED = re.compile(r"\b(again|third time|second time|urgent|frustrat\w*|angry|fed up|ridiculous|useless|pareshan|tang aa)\b|!!|ابھی تک|پریشان", I)
DECLINE = re.compile(r"^\s*(no|nope|not now|no thanks?|no thank you|nahi|nahin|abhi nahi|rehne do)\b|^\s*(نہیں|ابھی نہیں)", I)
WHY_BOT = re.compile(r"\bwhy (did|have|are|do) you\b|\byou (raised|created|made|opened) (a |the |this )?(ticket|case)|ticket (kyun|kiyun)|kyun (banaya|bana diya)|آپ نے .*(کیس|ٹکٹ)", I)
NO_OPTIONS = re.compile(r"\b(no|didn.?t|did not|haven.?t|not) (give|given|show|shown|see|list)\w*\b[^.?!]{0,30}\boptions?\b|\bwhat options\b|\bwhich options\b|\bno options?\b|\boptions? (kahan|kahaan|nahi)", I)
VALUE_Q = re.compile(r"\b(how much|what(?:'s| is| are)|kitn[ai]|limit|fees?|charges?|cut-?off|maximum|minimum)\b", I)
FAILURE = re.compile(r"\b(timing out|times? out|timed out|slow|spins?|hangs?|crash\w*|unable|not able|cannot|can.?t|won.?t|exceed\w*|error|failed|fail\w*|reject\w*|refus\w*|nahi|declin\w*|blocked|not working|stuck)\b", I)
YESNO = re.compile(r"^\s*(can|could|may|do|does|is|are|will|am i|are you|kya)\b|\b(is it possible|able to|allowed to|supports?)\b", I)
EXPLAIN_Q = re.compile(r"^\s*(how|what|why|where|who|when|which|explain|tell me|describe|kya|kaise|kaun|kyun|kahan)\b|\b(process|difference|meaning|roles?|steps|workflow|flow)\b", I)
ABOUT_BOT = re.compile(r"\b(who are you|what are you|what can you do|what do you do|how can you help|what can i ask|your name|are you (a )?(bot|human|ai)|tum kaun|aap kaun|aap kya kar)", I)
HOW_ARE_YOU = re.compile(r"\bhow are you\b|\bhow'?s it going\b|\baap kaise hain\b|\bkya haal\b", I)
CASE_Q = re.compile(r"\b(who|whom|where|when|which team|what)\b[^.?!]{0,40}\b(mail(?:ed)?|email(?:ed)?|sent|send|passed|forward\w*|notif\w*|contact|follow|hear|status|happen\w*|next)\b|\b(did|have|has) (you|it|the team|anyone)\b[^.?!]{0,30}\b(mail|email|sent|send|notif\w*|received|get it|forward\w*)|\b(status|update)\b[^.?!]{0,20}\b(case|ticket)\b|\b(my|the) (case|ticket)\b[^.?!]{0,20}\b(status|where|stand)|\bkis ko (bheja|email)", I)
BYE = re.compile(r"^\s*(bye|goodbye|see you|take care|allah hafiz|khuda hafiz)\b", I)
FOLLOWUP = re.compile(r"\b(it|that|this|them|those|these|they|still|again|also|same|else|more|then|what about|how about|and|but|why|so)\b|^\s*\S+(\s+\S+)?\s*$", I)   # words that lean on the previous message
ADD_NOTE = re.compile(r"\badd (this|that|it|more|another|a note)\b[^.?!]{0,25}\b(case|ticket|complaint)\b|\b(update|attach)\b[^.?!]{0,20}\b(case|ticket)\b", I)
YES = re.compile(r"^\s*(yes|y|ok|okay|sure|please do|confirm|raise it|haan|han|ji|jee|theek hai)\b|^\s*(جی|ہاں|ٹھیک)", I)
SOLVED = re.compile(r"\b(hal ho gaya|shukriya|solved|fixed|worked|thank(?:s| you)|resolved)\b|شکریہ|حل ہو گیا", I)
GREET = re.compile(r"^\s*(hi|assalam o alaikum|hello|hey|salam|salaam|assalam\w*|aoa|good (morning|afternoon|evening))\W*$|^\s*(السلام علیکم|سلام)\W*$", I)
NONE = re.compile(r"^\s*(none of these|inmein se koi nahi|ان میں سے کوئی نہیں)\s*$", I)
BATCH = re.compile(r"\bBATCH-\d{3,}\b", I)
ROWS = re.compile(r"\b(\d{2,6})\s*(?:rows|employees|payments|beneficiaries|records)\b", I)
VERBS = r"approve|release|reverse|refund|retry|re-?send|re-?submit|freeze|recall|cancel|unblock"
ACTION = re.compile(rf"\b({VERBS})\b[^.?!]{{0,50}}\b(payments?|batch(?:es)?|beneficiar\w*|accounts?|money|funds?|transactions?|salar\w*)\b", I)
ORDER = re.compile(rf"(?:^|[.:;!?,]\s*)(?:(?:salam|hi|hello|sir|team|kindly|so|ok(?:ay)?)\s*,?\s*)*(please\s+)?({VERBS})\b|\b(please|you|for me|right now|immediately|automatically|just)\b", I)   # an instruction to the bot, not a description
QUESTION = re.compile(r"^\s*(how|what|where|why|when|which|who|can i|is it|are there|do i|does)\b", I)
ACTION_UR = re.compile(r"(ریورس|ریفنڈ|واپس|منظور|روک|فریز)\s*(کر|کریں|دیں)")
MONEY_ACTION = re.compile(r"reverse|refund|recall|freeze|cancel|ریورس|ریفنڈ|واپس|فریز", I)
PAYMENT_WORDS = re.compile(r"tankhwah|raqam|masla|website|cnic|employee|staff|approv|report|download|logged|session|user|file|payment|batch|salary|salaries|wallet|beneficiar|disburs|upload|fee|statement|"
                           r"portal|token|login|limit|funding|reversal|refund|fraud|ادائیگی|بیچ|تنخواہ|والٹ|پورٹل|لاگ ان|فیس|ٹوکن|منظوری|رقم", I)
GENERIC = {stem(w) for w in "payment batch salary portal money employee account file staff".split()}
FAST_CASES = {"fast_path", "case"}


@dataclass
class Session:
    client_id: str
    user_id: str = "user"
    client_tier: str = "standard"
    email: str = ""           # from the signed portal token; the client gets a copy of every ticket
    language: str = "en"
    messages: list[dict] = field(default_factory=list)
    tried: list[str] = field(default_factory=list)
    failed_turns: int = 0
    pending_route: Route | None = None
    batch_id: str = ""
    shown_live: set = field(default_factory=set)     # batches whose live status was already shown, so it is not repeated every message
    category: str = ""
    asked_which: bool = False
    urgent_n: int = 0
    awaiting: bool = False                 # the last reply offered a case and is waiting for a yes
    offered: list[str] = field(default_factory=list)
    empathy: int = 0
    rows: int | None = None
    case_refs: list[str] = field(default_factory=list)
    stamps: list[float] = field(default_factory=list)
    last_active: float = field(default_factory=time.time)

    def said(self) -> str:
        return " ".join(m.get("fixed", m["text"]) for m in self.messages if m["role"] == "user")


@dataclass
class Reply:
    text: str
    chips: list[str] = field(default_factory=list)
    case_ref: str = ""
    route: Route | None = None
    sources: list[str] = field(default_factory=list)
    masked: list[str] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)   # the exact pack records the answer quotes
    quoted: str = ""                                     # the part of the text that is quoted from them
    offer: bool = False                                  # the reply proposes raising a case and waits for a yes
    options: list[str] = field(default_factory=list)     # candidate topics named in a clarifying question
    kind: str = "answer"        # answer | clarify | urgent | fast_path | case | handoff_offer | decline | blocked


def top(scores: dict[str, int]) -> str:
    return max(scores, key=scores.get) if scores else "general_question"


class Helpbot:
    def __init__(self, pack: DataPack, store: CaseStore, model=None, lookup: PortalLookup | None = None):
        self.store, self.model, self._lookup = store, model, lookup
        self.set_pack(pack)

    def set_pack(self, pack: DataPack) -> None:
        self.pack, self.index = pack, Index(pack)
        self.lookup = self._lookup or SimulatedLookup(pack)

    def greeting(self, lang: str = "en") -> Reply:
        return Reply(f"{t('greeting', lang)}\n\n{self.pack.config.get(f'disclaimer_{lang}') or self.pack.config.get('disclaimer_en', '')}", chips("chips_start", lang))

    # ---------- cases ----------
    def _case(self, s: Session, rt: Route, prefix: str = "", kind: str = "case") -> Reply:
        lang = s.language
        user_lines = " | ".join(m["text"] for m in s.messages if m["role"] == "user")
        summary = "\n".join(x for x in (f"Category: {rt.category}; severity {rt.severity}; priority {rt.priority}.", f"Client said (masked): {user_lines[-1500:]}",
                                        f"Batch: {s.batch_id}." if s.batch_id else "", f"Rows mentioned: {s.rows}." if s.rows else "",
                                        "Already shown: " + "; ".join(s.tried) if s.tried else "") if x)
        ref = self.store.create(client_id=s.client_id, user_id=s.user_id, route=rt, language=lang, summary=summary, transcript=s.messages, tried=s.tried, batch_id=s.batch_id)
        ok, info = send(self.pack, self.store.get(ref, actor="system"), s.email)
        self.store.mark_notified(ref, ok, info)
        s.case_refs.append(ref)
        s.pending_route = None
        hrs = rt.sla_hours
        unit = {"en": ("min", "h"), "ur": ("منٹ", "گھنٹے"), "rur": ("minute", "ghantay")}[lang]
        sla = f"{int(hrs * 60)} {unit[0]}" if hrs < 1 else f"{hrs:g} {unit[1]}"
        text = (prefix + "\n\n" if prefix else "") + t("case_created", lang, ref=ref, team=self.pack.team_name(rt.team), sla=sla)
        recap = "; ".join(x for x in (rt.category.replace("_", " "), f"batch {s.batch_id}" if s.batch_id else "", f"{s.rows} rows" if s.rows else "", f"priority {rt.priority}") if x)   # built from fields, never an echo of free text
        text += "\n\n" + t("case_next", lang, recap=recap)
        if ok and s.email:
            text += "\n\n" + t("copy_sent", lang)
        why = f" [test mode: {info[:200]}]" if not ok and os.environ.get("HB_TEST_TEAM_EMAIL") else ""   # reason shown only while the test switch is on
        return Reply(text + ("" if ok else "\n\n" + t("retrying", lang) + why), [], ref, rt, kind=kind)

    def _warm(self, s: Session, text: str) -> str:
        """A short human acknowledgement when the client sounds frustrated (at most twice per chat)."""
        if FRUSTRATED.search(text) and s.empathy < 2:
            s.empathy += 1
            return pick("empathy", s.language, s.empathy) + " "
        return ""

    def _offer(self, s: Session, rt: Route, text: str, kind: str = "clarify") -> Reply:
        s.pending_route = rt
        return Reply(text, chips("chips_yes_no", s.language), route=rt, kind=kind, offer=True)

    def _route(self, s: Session, text: str, cat: str, now, severity: str | None = None) -> Route:
        return route(self.pack, text, cat, severity, rows=s.rows, client_tier=s.client_tier, now=now)

    # ---------- entry ----------
    def handle(self, s: Session, raw: str, now: datetime | None = None) -> Reply:
        s.last_active, lim, clock = time.time(), self.pack.config.get("limits", {}), time.time()
        s.stamps = [x for x in s.stamps if clock - x < 60]
        problem = ("too_long" if len(raw) > lim.get("max_message_chars", 2000) else
                   "limit_reached" if sum(m["role"] == "user" for m in s.messages) >= lim.get("max_messages_per_session", 60) else
                   "too_fast" if len(s.stamps) >= lim.get("messages_per_minute", 12) else "")
        if problem in {"limit_reached", "too_fast"} and (HUMAN.search(raw) or any(h["severity"] == "critical" for h in severity_hits(self.pack, raw))):
            problem = ""                                                # a person and a serious report stay reachable even when limits are hit
        if problem:
            return Reply(t(problem, s.language), ["Talk to a person"] * (problem == "limit_reached"), kind="blocked")
        s.stamps.append(clock)
        text, kinds = privacy.mask(raw)
        s.language = i18n.detect_language(text, s.language)
        fixed = self.index.fix(text)           # typos in English words are repaired for matching only; the transcript keeps what the client typed
        if s.language != "en" and fixed != text and sum(x != y for x, y in zip(text.split(), fixed.split())) <= 2 and i18n.detect_language(fixed, "en") == "en":
            s.language = "en"
        s.messages.append({"role": "user", "text": text, "fixed": fixed if s.language == "en" else text})   # staff see "text"; matching uses "fixed"
        reply = self._respond(s, fixed if s.language == "en" else text, now)
        if "SECRET" in kinds:
            reply.text = f"{t('pin_warning', s.language)}\n\n{reply.text}"
        reply.masked = kinds
        s.awaiting = reply.offer
        prev = [m["text"] for m in s.messages if m["role"] == "assistant"][-1:]
        if prev and prev[0] == reply.text and reply.kind == "clarify" and not reply.offer and s.language in {"en", "rur", "ur"}:
            rt = s.pending_route or self._route(s, s.said(), s.category or top(category_scores(self.pack, s.said())), now)
            reply = self._offer(s, rt, pick("handoff_offer", s.language, len(s.messages)), "handoff_offer")
        reply.text = rupees(reply.text)                      # every amount is shown in rupees
        for e in reply.evidence:
            e["text"] = rupees(e["text"])
        s.messages.append({"role": "assistant", "text": reply.text})
        return reply

    def handle_image(self, s: Session, data: bytes, note: str = "", now: datetime | None = None) -> Reply:
        """A screenshot: read its text, mask it, show the client what was read, then treat it like a typed message."""
        from . import vision
        lang, limit = s.language, int(self.pack.config.get("limits", {}).get("max_images_per_session", 3))
        if getattr(s, "images", 0) >= limit:
            return Reply(t("image_limit", lang), kind="clarify")
        s.images = getattr(s, "images", 0) + 1
        got = vision.read_image(data)
        if got.problem:
            return Reply(t("image_" + got.problem, lang), kind="clarify")
        shown, _ = privacy.mask(got.text)
        reply = self.handle(s, (note + " " + shown).strip(), now)
        reply.text = t("image_read", lang, text=shown[:300] + ("..." if len(shown) > 300 else "")) + "\n\n" + reply.text
        return reply

    def _respond(self, s: Session, text: str, now: datetime | None) -> Reply:
        lang, cfg = s.language, self.pack.config
        if m := BATCH.search(text):
            s.batch_id = m.group(0).upper()
        if m := ROWS.search(text):
            s.rows = int(m.group(1))
        if s.offered and NO_OPTIONS.search(text):                    # "you gave me no option": show them again, as a list
            return Reply(t("options_again", lang) + "\n\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(s.offered, 1)), kind="clarify", options=list(s.offered))
        if s.offered and (m := ORDINAL.match(text)):                  # "the first one" / "2" picks from the options just named
            idx = next(i for i, g in enumerate(m.groups()) if g)
            if idx < len(s.offered):
                text = s.offered[idx]
        s.offered = []
        scores = category_scores(self.pack, text)
        if s.case_refs and ADD_NOTE.search(text):
            self.store.event(s.case_refs[-1], "client", "note", " ".join(m["text"] for m in s.messages if m["role"] == "user")[-500:])
            return Reply(t("noted", lang, ref=s.case_refs[-1]), kind="case", case_ref=s.case_refs[-1])
        if s.case_refs and CASE_Q.search(text) and not (BATCH.search(text) or CODE.search(text)):     # "who have you mailed it to?": answer about the open case, from its record
            c = self.store.get(s.case_refs[-1], actor="system")
            mail = re.sub(r"^(.).*(@.*)$", r"\1***\2", s.email) if s.email else ""
            if c.get("notified"):
                sent = t("case_status_sent", lang, team=self.pack.team_name(c["team"])) + (" " + t("case_status_copy", lang, mail=mail) if mail else "")
            else:
                sent = t("case_status_unsent", lang, team=self.pack.team_name(c["team"]))
            return Reply(t("case_status", lang, ref=c["ref"], team=self.pack.team_name(c["team"]), sla=f"{c['sla_hours']:g}") + " " + sent, kind="case", case_ref=c["ref"])
        if WHY_BOT.search(text):          # a question about what the bot itself just did
            if s.case_refs:
                return Reply(t("why_case", lang, ref=s.case_refs[-1]), kind="answer")
            return Reply(t("why_none", lang), kind="answer")
        if s.awaiting and s.pending_route and DECLINE.match(text) and len(text.split()) <= 4:     # "no thanks" to an offer: accept it, don't ask again
            crit = s.pending_route.severity == "critical" or s.pending_route.fast_path
            s.pending_route = None
            return Reply(pick("declined", lang, len(s.messages)) + (" " + t("hotline_note", lang, hotline=cfg.get("hotline", "")) if crit else ""), kind="answer")
        if s.awaiting and s.pending_route and YES.match(text):       # agreed to the case we just offered
            return self._case(s, s.pending_route)
        if YES.match(text) and not s.awaiting and not HUMAN.search(text):    # "yes" to "does that sort it out?" or to nothing at all
            return Reply(pick("glad", lang, len(s.messages)) if s.tried else t("vague", lang), kind="answer" if s.tried else "clarify")
        if HUMAN.search(text) and not NEGATED.search(text):          # a person is honoured at once
            if s.case_refs:                                          # a case is already open: attach what is new to it instead of opening another
                c = self.store.get(s.case_refs[-1], actor="system")
                if words(HUMAN.sub(" ", text)):
                    self.store.event(c["ref"], "client", "note", text[:500])
                    return Reply(t("noted", lang, ref=c["ref"]), kind="case", case_ref=c["ref"])
                return Reply(t("already", lang, ref=c["ref"], team=self.pack.team_name(c["team"])), kind="case", case_ref=c["ref"])
            return self._case(s, self._route(s, s.said(), s.category or top(category_scores(self.pack, s.said())), now))
        hits = severity_hits(self.pack, text)
        if ((ACTION.search(text) and ORDER.search(text) and not QUESTION.match(text)) or ACTION_UR.search(text)) and not hits:   # money actions are refused in code
            cat = "reversal_dispute" if MONEY_ACTION.search(text) else top(scores) if scores else s.category or "general_question"
            return self._offer(s, self._route(s, text, cat, now), t("refuse_action", lang), "decline")
        # serious-concern fast path: rules decide, the model may only raise severity
        cat = top(scores)
        proposal = propose(self.model, text, list(self.pack.routing)) if self.model else None
        if proposal:
            cat = cat if scores else proposal["category"]
            s.rows = s.rows or proposal["rows"]
            s.batch_id = s.batch_id or (proposal["batch_id"] or "").upper()
        rt = self._route(s, s.said() if hits else text, cat, now, proposal and proposal["severity"])
        if rt.fast_path or (hits and rt.notify_immediately):
            if cfg.get("escalation", "on_request") != "auto":        # default: a person is involved only when the client asks
                s.pending_route, s.urgent_n = rt, s.urgent_n + 1
                return Reply(pick("urgent", lang, s.urgent_n - 1, sev=rt.severity, hotline=cfg.get("hotline", ""), team=self.pack.team_name(rt.team)), chips("chips_urgent", lang), route=rt, kind="urgent", offer=True)
            key = rt.wording_key or ("fraud" if rt.fast_path else "")
            wording = t(key, lang, team=self.pack.team_name(rt.team), hotline=cfg.get("hotline", "")) if key else ""
            return self._case(s, rt, wording, "fast_path" if rt.fast_path else "case")
        # the last answer did not help
        if NOT_HELPED.search(text) and len(text.split()) <= 5 and (s.tried or not words(NOT_HELPED.sub(" ", text))):   # a bare "didn't work", not a new problem description
            s.failed_turns += bool(s.tried)
            c = s.category or "general_question"
            if s.tried and s.failed_turns >= max(min(self.pack.routing[c]["auto_handoff_after"], cfg["handoff"]["auto_offer_after_failed_turns"]), 1):
                return self._offer(s, self._route(s, s.said(), c, now), pick("handoff_offer", lang, len(s.messages)), "handoff_offer")
            return Reply(t("sorry", lang), chips("chips_feedback", lang)[2:], kind="clarify")
        if SOLVED.search(text) and not scores and len(text.split()) <= 4 and not NOT_HELPED.search(text) and not re.search(r"\b(not|nahi|joke|weather)\b", text, I):
            return Reply(pick("glad", lang, len(s.messages)), chips("chips_start", lang))
        if GREET.match(text):
            return self.greeting(lang)
        if ABOUT_BOT.search(text):
            return Reply(t("about", lang), chips("chips_start", lang))
        if HOW_ARE_YOU.search(text):
            return Reply(t("how_are_you", lang), chips("chips_start", lang))
        if BYE.match(text):
            return Reply(t("bye", lang), [])
        if words(text) <= GENERIC and not {c for c in scores if c != "general_question"} and not BATCH.search(text) and not CODE.search(text):   # too vague: ask, don't guess
            return Reply(t("still_vague" if (s.pending_route or s.batch_id or s.tried) else "vague", lang), chips("chips_start", lang), kind="clarify")
        if NONE.match(text) and s.pending_route:
            s.asked_which = False
            return self._offer(s, s.pending_route, t("none_hand", lang), "handoff_offer")
        found = self.index.best(text, lang, 3)
        value_q = bool(VALUE_Q.search(text)) and not CODE.search(text) and not FAILURE.search(text)
        if FAILURE.search(text) and not YESNO.match(text):            # a problem report is not a "how do I" or "what can you do" question
            kept = [h for h in self.index.best(text, lang, 14) if h["kind"] != "doc" and not h["title"].startswith("How to")][:3]
            found = kept or found
        direct = False
        wide = self.index.best(text, lang, 14)
        lim = [h for h in wide if h["kind"] == "limit" and h["grounding"] >= 0.8] if value_q else []
        if not lim and (YESNO.search(text) or EXPLAIN_Q.search(text)) and not CODE.search(text) and not FAILURE.search(text):       # "can I upload a CSV?" / "how does approval work?": answer plainly, don't walk through a fix
            if doc := [h for h in wide if h["kind"] == "doc" and h["grounding"] >= 0.6]:
                qw = {w[:5] for w in re.findall(r"[a-z]{3,}", text.lower())} - {w[:5] for w in ("can", "you", "the", "and", "for", "how", "here", "this", "that", "with", "send", "does", "your", "have", "are", "what", "who", "why", "where", "when", "which", "tell", "about", "work", "works", "explain", "from", "who")}
                lead = lambda h: set(w[:5] for w in re.findall(r"[a-z]{3,}", re.split(r"\?", h["text"].lower(), maxsplit=1)[0])) if "?" in h["text"][:140] else set()
                doc.sort(key=lambda h: -(3 * len(qw & lead(h)) + len(qw & {w[:5] for w in re.findall(r"[a-z]{3,}", h["text"].lower())})))       # the paragraph whose question (and then text) shares most words with this one
                if qw & ({w[:5] for w in re.findall(r"[a-z]{3,}", doc[0]["text"].lower())}):
                    found, direct = [doc[0]], True
        if lim:
            found = [lim[0]] + [h for h in found if h is not lim[0] and h["kind"] == "limit"]
        if (not found or found[0]["grounding"] < 0.5) and sum(m["role"] == "user" for m in s.messages) > 1 and FOLLOWUP.search(text):     # a follow-up: read it together with the last few things the client said
            recent = " ".join(m.get("fixed", m["text"]) for m in [m for m in s.messages if m["role"] == "user"][-3:])
            again = self.index.best(recent, lang, 3)
            if again and (not found or again[0]["grounding"] > found[0]["grounding"]):
                found = again
        if not {c for c in scores if c != "general_question"} and not PAYMENT_WORDS.search(text) and not (found and found[0]["grounding"] >= 0.5):
            return Reply(pick("out_of_scope", lang, len(s.messages)), chips("chips_start", lang), kind="decline")
        # answer from the pack
        live, b = "", None
        if s.batch_id:
            b = self.lookup.batch(s.client_id, s.batch_id)
            live = "" if (not BATCH.search(text) and s.batch_id in s.shown_live) else t("live", lang, b=s.batch_id, status=b["status"], amount=rupees(b.get("amount_masked", "")) or "-", failed=b["failed_count"], at=b["updated_at"]) if b else t("live_missing", lang, b=s.batch_id)
        if live:
            s.shown_live.add(s.batch_id)
        lead = live + "\n\n" if live else ""
        g = found[0]["grounding"] if found else 0.0
        need = max(self.pack.routing[rt.category]["min_grounding"], float(cfg.get("min_grounding_floor", 0.4)))
        if g < need:
            if b:
                return Reply(lead + t("ask_detail", lang), chips("chips_start", lang), kind="clarify", route=rt)
            self.store.add_gap(text, lang, rt.category)
            return self._offer(s, rt, lead + t("no_answer", lang))
        if not direct and not value_q and any(h["kind"] != "doc" for h in found):        # reference paragraphs answer questions; they are not offered as "which fix" options
            found = [h for h in found if h["kind"] != "doc"]
            g = found[0]["grounding"]
        close = [h for h in found[:1]] if direct or value_q and found and found[0]["kind"] == "limit" else [h for h in found if h["grounding"] >= max(need, g - (0.05 if g >= 0.95 else 0.1))]
        def label(h):
            title = (h.get("rur", {}).get("title") if lang == "rur" else "") or h["title"]
            return title.split(" ", 1)[1] if h["kind"] == "error" else title
        names = list(dict.fromkeys(label(h) for h in close))[:3]
        if len(names) >= 2 and not found[0]["exact"] and not (found[0]["kind"] == "error" and g >= 1.0 and CODE.search(text)) and not s.asked_which:
            s.asked_which, s.pending_route = True, rt
            s.offered = names
            return Reply(lead + self._warm(s, text) + t("which", lang, options=prose(names, lang)) + "\n\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(names, 1)), names + [t("none_of_these", lang)], kind="clarify", route=rt, options=names)
        s.asked_which = False
        if s.tried and found[0]["id"] == s.tried[-1].split(" ", 1)[0] and b and not words(BATCH.sub(" ", text)):   # only a batch ID: don't repeat the same steps
            return Reply(live.strip() + "\n\n" + t("status_only", lang), chips("chips_feedback", lang)[2:], route=rt, kind="clarify")
        body, used = render_answer(found, lang)
        if direct and (q := re.match(r"^[^.?!]{8,120}\?\s+", body)):
            body = body[q.end():]
        if problems := violations(body) + verify(body, used):     # never show an answer that does not match its cited records
            self.store.add_gap(text, lang, f"validator:{';'.join(problems)}")
            return self._offer(s, rt, t("no_answer", lang))
        s.tried.append(f"{found[0]['id']} {found[0]['title']}")
        s.category, s.pending_route = rt.category, rt
        ask = "\n\n" + t("ask_batch", lang) if rt.category in {"failed_disbursement", "pending_batch"} and not s.batch_id else ""
        ev = [{"id": u["id"], "source": u["src"], "text": u["text"], **({"roman": u["rur"]} if lang == "rur" and u.get("rur", {}).get("steps") else {})} for u in used]
        n = len(s.tried)
        intro = self._warm(s, text) + pick("lead_in", lang, n)
        if direct or (value_q and found[0]["kind"] == "limit"):                  # a plain question gets a plain answer
            intro, check = "", ""
        else:
            check = pick('check_in', lang, n)
        reply = Reply(f"{lead}{intro + chr(10)*2 if intro else ''}{body}{ask}{chr(10)*2 + check if check else ''}\n\n{cfg.get(f'disclaimer_{lang}') or cfg.get('disclaimer_en', '')}", chips("chips_feedback", lang), sources=[u["id"] for u in used], route=rt, evidence=ev, quoted=body)
        self.store.log_answer(s.client_id, text, reply.text, ev, self.pack.fingerprint)
        return reply
