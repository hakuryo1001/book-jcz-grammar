import JczGrammar.Decision

namespace JczGrammar

/-
Segmented words for the examples in `engine/tests/test_tagger.py`.
Tags are the part of speech the host tests need. A glued word such as `食咗`
is what the peel splits; `唔` and `知道` stay two words because `知道` is a verb.
-/

def zoWords : List Word :=
  [word "佢", word "食咗" .verb, word "飯" .noun, word "。"]

def ngoWords : List Word :=
  [word "我", word "食咗" .verb, word "飯" .noun, word "。"]

def topicWords : List Word :=
  [word "邏輯" .noun, word "呢", word "，", word "就係", word "憑" .verb, word "形式" .noun,
   word "嚟", word "保真" .verb, word "。"]

def demWords : List Word :=
  [word "呢", word "本", word "書" .noun]

def possNounWords : List Word :=
  [word "學生" .noun, word "嘅", word "書" .noun]

def possPronWords : List Word :=
  [word "我哋", word "嘅", word "定義" .noun]

def relWords : List Word :=
  [word "讀" .verb, word "哲學" .noun, word "嘅", word "學生" .noun]

def finalWords : List Word :=
  [word "係", word "咁", word "嘅", word "。"]

def waaLexWords : List Word :=
  [word "佢", word "嘅", word "話"]

def gewaaWords : List Word :=
  [word "噉", word "嘅", word "話"]

def waaCompWords : List Word :=
  [word "重點" .noun, word "就係", word "話", word "蘋果" .noun, word "可能", word "唔",
   word "跌" .verb, word "。"]

def compWords : List Word :=
  [word "佢", word "高過" .adj, word "我", word "。"]

def expWords : List Word :=
  [word "我", word "食過" .verb, word "飯" .noun, word "。"]

def clearWords : List Word :=
  [word "唔清楚" .adj]

def knowWords : List Word :=
  [word "唔", word "知道" .verb]

def handTopic : List Word :=
  [word "邏輯" .noun, word "呢", word "，"]

def findText (ts : List Token) (s : String) : Option Token :=
  ts.find? fun t => t.morph.text == s

def countRule (ts : List Token) (r : RuleId) : Nat :=
  (ts.filter fun t => t.morph.rule == some r).length

def perfectiveOk (ts : List Token) : Bool :=
  countRule ts .aspZo == 1 &&
    (match findText ts "咗" with
      | some t =>
        t.bound && t.morph.rule == some .aspZo && t.morph.converts && t.morph.reading == some "zo2"
      | none => false) &&
    (match findText ts "食" with
      | some t => !t.morph.converts
      | none => false) &&
    (match findText ts "飯" with
      | some t => t.morph.cat == .content && !t.morph.converts
      | none => false)

def pronounOk (ts : List Token) : Bool :=
  match findText ts "我" with
  | some t => t.morph.cat == .pronoun && !t.morph.converts
  | none => false

def ruleIs (ts : List Token) (s : String) (r : RuleId) : Bool :=
  match findText ts s with
  | some t => t.morph.rule == some r
  | none => false

def clearOk (ts : List Token) : Bool :=
  match findText ts "唔", findText ts "清楚" with
  | some neg, some stem =>
    neg.morph.rule == some .negM && !neg.bound && stem.bound && stem.morph.text == "清楚"
  | _, _ => false

def knowOk (ts : List Token) : Bool :=
  ts.map (fun t => t.morph.text) == ["唔", "知道"] && ts.all fun t => !t.bound

def whole (s : String) (ts : List Token) : Bool :=
  ts.map (fun t => t.morph.text) == [s] &&
    match ts with
    | [t] => t.morph.cat == .content
    | _ => false

def handOk (ts : List Token) : Bool :=
  match findText ts "呢" with
  | some t => t.morph.rule == some .neTopic && t.morph.reading == some "ne1"
  | none => false

theorem perfective_is_bound :
    perfectiveOk (analyze zoWords) = true := by
  decide

theorem pronoun_is_tagged_but_not_converted :
    pronounOk (analyze ngoWords) = true := by
  decide

theorem topic_versus_demonstrative :
    ruleIs (analyze topicWords) "呢" .neTopic && ruleIs (analyze demWords) "呢" .neDem = true := by
  decide

theorem ge_poss_noun :
    ruleIs (analyze possNounWords) "嘅" .gePossNoun = true := by
  decide

theorem ge_poss_pron :
    ruleIs (analyze possPronWords) "嘅" .gePossPron = true := by
  decide

theorem ge_rel :
    ruleIs (analyze relWords) "嘅" .geRel = true := by
  decide

theorem ge_final :
    ruleIs (analyze finalWords) "嘅" .geFinal = true := by
  decide

theorem waa_lex_after_pronoun :
    ruleIs (analyze waaLexWords) "話" .waaLex = true := by
  decide

theorem gewaa_both_syllables :
    countRule (analyze gewaaWords) .gewaaCond = 2 := by
  decide

theorem complementizer_after_zauhai :
    ruleIs (analyze waaCompWords) "話" .waaComp = true := by
  decide

theorem comparative_versus_experiential :
    ruleIs (analyze compWords) "過" .compGwo && ruleIs (analyze expWords) "過" .aspGwo = true := by
  decide

theorem lexical_words_are_not_split :
    whole "要緊" (analyze [word "要緊"]) && whole "記得" (analyze [word "記得"]) = true := by
  decide

theorem negator_on_adjective_not_on_verb :
    clearOk (analyze clearWords) && knowOk (analyze knowWords) = true := by
  decide

theorem hand_built_topic :
    handOk (analyze handTopic) = true := by
  decide

end JczGrammar
