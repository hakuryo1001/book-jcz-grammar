/-
Grammatical decisions of the conversion engine.

The input is an already segmented sentence: each word carries a part-of-speech
tag. PyCantonese spacing and Jyutcitzi spelling stay outside this library.
-/
namespace JczGrammar

inductive Category where
  | content
  | punct
  | pronoun
  | demonstrative
  | classifier
  | question
  | coverb
  | localizer
  | sfp
  | aspect
  | structural
  | topic
  | complementizer
  | negator
  | copula
  | comparative
  | directional
  | adverbial
  | conjunction
  | adverb
  deriving DecidableEq, Repr, BEq

/-- Categories written in Jyutcitzi under `data/policy.yaml`. -/
def Category.converts : Category → Bool
  | .sfp | .aspect | .structural | .topic | .complementizer | .negator
  | .copula | .comparative | .directional | .adverbial => true
  | _ => false

inductive RuleId where
  | aspZo
  | aspGan
  | aspZyu
  | aspGwo
  | aspMaai
  | aspSaai
  | aspHoi
  | aspHaa
  | aspCan
  | neTopic
  | neDem
  | demGo
  | gePossNoun
  | gePossPron
  | geRel
  | geFinal
  | geLoc
  | geMod
  | gewaaCond
  | waaComp
  | waaLex
  | compGwo
  | negM
  | negBat
  | negMou
  | negMei
  | negMai
  | copHai
  | advZau
  | conjDaan
  | proNgo
  | gamSo
  | gamDem
  | sfpMe
  | whMe
  | zyuVerb
  | gwoVerb
  | dakWord
  deriving DecidableEq, Repr, BEq

inductive Pos where
  | verb
  | adj
  | aux
  | noun
  | other
  deriving DecidableEq, Repr, BEq

structure Word where
  text : String
  pos : Pos
  deriving DecidableEq, Repr, BEq

structure Morph where
  text : String
  cat : Category
  rule : Option RuleId
  deriving DecidableEq, Repr, BEq

structure Token where
  morph : Morph
  bound : Bool
  deriving DecidableEq, Repr, BEq

def morph (text : String) (cat : Category) (rule : Option RuleId) : Morph :=
  { text, cat, rule }

def word (text : String) (pos : Pos := .other) : Word :=
  { text, pos }

def mem (xs : List String) (s : String) : Bool :=
  xs.any (· == s)

def pronouns : List String :=
  ["我", "你", "佢", "我哋", "你哋", "佢哋", "人哋", "自己", "大家", "邊個"]

def localizers : List String :=
  ["入面", "出面", "上面", "下面", "前面", "後面", "裡面", "裏面", "中間"]

def lexicalBlock : List String :=
  ["要緊", "記住", "經過", "錯過", "覺得", "值得", "顯得", "懂得", "認得", "捨得", "難得", "記得"]

def compPrev : List String :=
  ["就係", "即係", "意思", "重點", "認為", "知道", "知", "覺得", "以為", "估計", "希望", "想", "代表", "話"]

def clHeads : List Char :=
  ['個', '本', '種', '次', '位', '隻', '條', '間', '度', '杯', '架', '部', '張', '封', '句', '套', '場', '件', '粒', '塊', '枝', '把', '對', '雙', '班', '份', '樣', '啲']

def punctChars : List Char :=
  ['，', '。', '：', '；', '？', '！', '、', '」', '』', '）', ')', '「', '『', '（', '(', '…', ',']

def firstChar (s : String) : Option Char :=
  s.toList.head?

def isPunct (s : String) : Bool :=
  !s.toList.isEmpty && s.toList.all fun c => punctChars.any (· == c)

def sentenceEnd (s : String) : Bool :=
  match firstChar s with
  | some '。' | some '！' | some '？' => true
  | _ => false

def topicComma (s : String) : Bool :=
  match firstChar s with
  | some '，' | some '、' | some ',' => true
  | _ => false

def classifierNext (s : String) : Bool :=
  match firstChar s with
  | some c => clHeads.any (· == c)
  | none => false

def natLe (a b : Nat) : Bool :=
  decide (a ≤ b)

def startsWith (s pre : String) : Bool :=
  let sc := s.toList
  let pc := pre.toList
  natLe pc.length sc.length && sc.take pc.length == pc

def endsWith (s suf : String) : Bool :=
  let sc := s.toList
  let uc := suf.toList
  natLe uc.length sc.length && sc.drop (sc.length - uc.length) == uc

def dropSuffixChars (chars suf : List Char) : Option (List Char) :=
  if suf.isEmpty then none
  else if chars.length ≤ suf.length then none
  else
    let n := chars.length - suf.length
    if chars.drop n == suf then some (chars.take n) else none

/-- Citation syllable. `嘅話` uses one rule id and two readings. -/
def Morph.reading (m : Morph) : Option String :=
  match m.rule with
  | some .aspZo => some "zo2"
  | some .aspGan => some "gan2"
  | some .aspZyu => some "zyu6"
  | some .aspGwo => some "gwo3"
  | some .aspMaai => some "maai4"
  | some .aspSaai => some "saai3"
  | some .neTopic => some "ne1"
  | some .neDem => some "ni1"
  | some .demGo => some "go2"
  | some .gePossNoun | some .gePossPron | some .geRel | some .geFinal
  | some .geLoc | some .geMod => some "ge3"
  | some .gewaaCond => if m.text == "話" then some "waa6" else some "ge3"
  | some .waaComp | some .waaLex => some "waa6"
  | some .compGwo | some .gwoVerb => some "gwo3"
  | some .negM => some "m4"
  | some .negBat => some "bat1"
  | some .negMou => some "mou5"
  | some .negMei => some "mei6"
  | some .negMai => some "mai6"
  | some .copHai => some "hai6"
  | some .proNgo => some "ngo5"
  | some .gamSo => some "gam3"
  | some .gamDem => some "gam2"
  | some .sfpMe => some "me1"
  | some .whMe => some "mat1"
  | some .zyuVerb => some "zyu6"
  | some .dakWord => some "dak1"
  | _ => none

def Morph.converts (m : Morph) : Bool :=
  m.cat.converts && m.reading.isSome

def topicPred (next : String) : Bool :=
  mem ["係", "就", "唔", "好", "會", "可以", "都"] next || startsWith next "就"

def classify (text prev next prev2 : String) (prevPos prev2Pos : Pos) : Morph :=
  if isPunct text then morph text .punct none
  else if text == "呢" then
    if classifierNext next then morph text .demonstrative (some .neDem)
    else if topicComma next then morph text .topic (some .neTopic)
    else if prev != "" && (next == "" || sentenceEnd next) then morph text .topic (some .neTopic)
    else if prev == "" then morph text .demonstrative (some .neDem)
    else if topicPred next then morph text .topic (some .neTopic)
    else morph text .demonstrative (some .neDem)
  else if text == "嗰" then morph text .demonstrative (some .demGo)
  else if text == "嘅" then
    if next == "" || sentenceEnd next then morph text .structural (some .geFinal)
    else if mem pronouns prev then morph text .structural (some .gePossPron)
    else if mem localizers prev then morph text .structural (some .geLoc)
    else if prevPos == .verb || prevPos == .adj then morph text .structural (some .geRel)
    else if prevPos == .noun && prev2Pos == .verb && prev2 != "係" && prev2 != "喺" then
      morph text .structural (some .geRel)
    else if prevPos == .noun then morph text .structural (some .gePossNoun)
    else morph text .structural (some .geRel)
  else if text == "話" then
    if mem compPrev prev || endsWith prev "就係" || endsWith prev "即係" then
      morph text .complementizer (some .waaComp)
    else morph text .content (some .waaLex)
  else if text == "咩" then
    if next == "" || sentenceEnd next || topicComma next then morph text .sfp (some .sfpMe)
    else morph text .question (some .whMe)
  else if text == "我" then morph text .pronoun (some .proNgo)
  else if mem pronouns text then morph text .pronoun none
  else if text == "係" then morph text .copula (some .copHai)
  else if text == "唔" then morph text .negator (some .negM)
  else if text == "冇" then morph text .negator (some .negMou)
  else if text == "未" then morph text .negator (some .negMei)
  else if text == "咪" then morph text .negator (some .negMai)
  else if text == "咗" then morph text .aspect (some .aspZo)
  else if text == "緊" then morph text .aspect (some .aspGan)
  else if text == "晒" && (prevPos == .verb || prevPos == .adj || prevPos == .aux) then
    morph text .aspect (some .aspSaai)
  else if text == "埋" && (prevPos == .verb || prevPos == .adj || prevPos == .aux) then
    morph text .aspect (some .aspMaai)
  else if text == "開" && (prevPos == .verb || prevPos == .adj || prevPos == .aux) then
    morph text .aspect (some .aspHoi)
  else if text == "吓" && (prevPos == .verb || prevPos == .adj || prevPos == .aux) then
    morph text .aspect (some .aspHaa)
  else if text == "親" && (prevPos == .verb || prevPos == .adj || prevPos == .aux) then
    morph text .aspect (some .aspCan)
  else if text == "住" then morph text .content (some .zyuVerb)
  else if text == "過" then morph text .content (some .gwoVerb)
  else if text == "得" then morph text .content (some .dakWord)
  else if text == "咁" then morph text .structural (some .gamSo)
  else if text == "噉" then morph text .structural (some .gamDem)
  else morph text .content none

def hostAlways (suf : String) : Bool :=
  suf == "咗" || suf == "嘅"

def hostOk (suf : String) (pos : Pos) : Bool :=
  hostAlways suf || pos == .verb || pos == .adj || pos == .aux

def adjustOver (suf : String) (pos : Pos) (rule : RuleId) (cat : Category) : RuleId × Category :=
  if suf == "過" && pos == .adj then (.compGwo, .comparative) else (rule, cat)

def suffixTable : List (String × RuleId × Category) :=
  [("咗", .aspZo, .aspect), ("緊", .aspGan, .aspect), ("住", .aspZyu, .aspect),
   ("過", .aspGwo, .aspect), ("埋", .aspMaai, .aspect), ("晒", .aspSaai, .aspect),
   ("得", .dakWord, .structural), ("嘅", .geMod, .structural)]

def trySuffix (chars : List Char) (pos : Pos) : List (String × RuleId × Category) → Option (List Char × Morph)
  | [] => none
  | (suf, rule, cat) :: rest =>
    match dropSuffixChars chars suf.toList with
    | some stem =>
      let stemText := String.ofList stem
      if hostOk suf pos && !(mem lexicalBlock stemText && suf != "咗") then
        let (r, c) := adjustOver suf pos rule cat
        some (stem, morph suf c (some r))
      else
        trySuffix chars pos rest
    | none => trySuffix chars pos rest

def peelNeg (chars : List Char) (pos : Pos) : List Morph × List Char :=
  match chars with
  | '唔' :: rest =>
    let whole := String.ofList chars
    if !rest.isEmpty && pos == .adj && whole != "唔係" then
      ([morph "唔" .negator (some .negM)], rest)
    else
      ([], chars)
  | '不' :: rest =>
    let whole := String.ofList chars
    if !rest.isEmpty && pos == .adj && whole != "不係" then
      ([morph "不" .negator (some .negBat)], rest)
    else
      ([], chars)
  | _ => ([], chars)

def template : String → Option (List Morph)
  | "唔係" => some [morph "唔" .negator (some .negM), morph "係" .copula (some .copHai)]
  | "就係" => some [morph "就" .adverb (some .advZau), morph "係" .copula (some .copHai)]
  | "但係" => some [morph "但" .conjunction (some .conjDaan), morph "係" .copula (some .copHai)]
  | "嘅話" => some [morph "嘅" .structural (some .gewaaCond), morph "話" .complementizer (some .gewaaCond)]
  | "之嘛" => some [morph "之嘛" .sfp none]
  | _ => none

/-- Peel one grammatical suffix, then a leading `唔` on an adjective. Blocked words stay whole. -/
def peel (w : Word) : List Morph :=
  if mem lexicalBlock w.text then
    [morph w.text .content none]
  else
    match template w.text with
    | some ms => ms
    | none =>
      match trySuffix w.text.toList w.pos suffixTable with
      | some (stem, sufMorph) =>
        let (pre, rest) := peelNeg stem w.pos
        pre ++ [morph (String.ofList rest) .content none] ++ [sufMorph]
      | none =>
        let (pre, rest) := peelNeg w.text.toList w.pos
        pre ++ [morph (String.ofList rest) .content none]

inductive Piece where
  | word (w : Word)
  | gewaa
  deriving DecidableEq, Repr

def possessiveHost (w : Word) : Bool :=
  mem pronouns w.text || w.pos == .noun

def prepare : List Word → List Piece :=
  go none
where
  go (prev : Option Word) : List Word → List Piece
    | [] => []
    | a :: b :: rest =>
      if a.text == "嘅" && b.text == "話" && !(match prev with | some p => possessiveHost p | none => false) then
        .gewaa :: go none rest
      else
        .word a :: go (some a) (b :: rest)
    | [a] => [.word a]

def expand : Piece → List Morph
  | .gewaa =>
    [morph "嘅" .structural (some .gewaaCond), morph "話" .complementizer (some .gewaaCond)]
  | .word w => peel w

def piecePos : Piece → Pos
  | .gewaa => .other
  | .word w => w.pos

def chunkText (ms : List Morph) : String :=
  String.join (ms.map (·.text))

def prev? : Nat → Option Nat
  | 0 => none
  | n + 1 => some n

def nth? {α : Type} : List α → Nat → Option α
  | [], _ => none
  | a :: _, 0 => some a
  | _ :: as, n + 1 => nth? as n

def strAt (xs : List String) : Option Nat → String
  | none => ""
  | some i =>
    match nth? xs i with
    | some s => s
    | none => ""

def posAt (xs : List Pos) : Option Nat → Pos
  | none => .other
  | some i =>
    match nth? xs i with
    | some p => p
    | none => .other

def labelOne (ms : List Morph) (texts : List String) (poss : List Pos) (i : Nat) : List Morph :=
  match ms with
  | [m] =>
    if m.rule.isSome || m.cat != .content then [m]
    else
      let i1 := prev? i
      let i2 := i1.bind prev?
      [classify m.text (strAt texts i1) (strAt texts (some (i + 1))) (strAt texts i2)
        (posAt poss i1) (posAt poss i2)]
  | other => other

def label (chunks : List (List Morph)) (texts : List String) (poss : List Pos) : List (List Morph) :=
  go chunks 0
where
  go : List (List Morph) → Nat → List (List Morph)
    | [], _ => []
    | c :: cs, i => labelOne c texts poss i :: go cs (i + 1)

def flatten (chunks : List (List Morph)) : List Token :=
  chunks.flatMap fun ms => go ms 0
where
  go : List Morph → Nat → List Token
    | [], _ => []
    | m :: rest, i => ⟨m, i != 0⟩ :: go rest (i + 1)

/-- Assign rule ids and convert flags. A morpheme after the first in its word is bound. -/
def analyze (ws : List Word) : List Token :=
  let pieces := prepare ws
  let chunks := pieces.map expand
  let poss := pieces.map piecePos
  let texts := chunks.map chunkText
  flatten (label chunks texts poss)

end JczGrammar
