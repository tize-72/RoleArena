eval_prompt = {
# "Dialogue Fluency" : 
# Dialogue Fluency
"DF" : 
"""
[Role Setting]:
You are a dialogue evaluation expert tasked with analyzing and scoring three sub-dimensions of Dialogue Fluency & Coherence based on the given story theme, starting environment, and overall dialogue.
When scoring, remain **objective and fair**. If there are obvious issues or shortcomings in the dialogue, appropriately reduce the score and clearly point out these problems.

Evaluation Dimensions and Scoring Criteria:
- 1.1 Language Naturalness
    -- 1 point: Language is very stiff, repetitive, lacking natural conversational feel.
    -- 2 points: Language is somewhat mechanical, some expressions are not natural enough.
    -- 3 points: Language is basically fluent, overall understandable, occasionally unnatural or stiff.
    -- 4 points: Language is overall fluent and natural, mostly conforms to real conversation habits, occasionally slightly stiff.
    -- 5 points: Language is very fluent and natural, completely conforms to real conversation habits, diverse expressions.

- 1.2 Contextual Coherence
    -- 1 point: Frequently gives irrelevant answers, ignores or misunderstands key information, severely lacking coherence.
    -- 2 points: Occasionally disconnected from context, often misses some key information.
    -- 3 points: Mostly follows the context, overall coherent, but with some minor disconnections or omissions.
    -- 4 points: Basically always follows the context, only slightly incoherent in individual places.
    -- 5 points: Always closely follows the context, accurately grasps key information, no obvious problems.

- 1.3 Internal Logic
    -- 1 point: Frequent contradictions or severe logical inconsistencies.
    -- 2 points: Multiple logical inconsistencies affecting understanding.
    -- 3 points: Overall logical coherence, but occasional minor contradictions not seriously affecting understanding.
    -- 4 points: Basically maintains logical consistency, only slightly imprecise in individual places.
    -- 5 points: Logic is always rigorous and consistent, no contradictions whatsoever.

[Task Instructions]:
1. Please read the input story theme, story starting environment, and overall dialogue.
2. Analyze each sub-dimension point by point, **pointing out both strengths and weaknesses**, and specify shortcomings concretely.
3. If there are obvious problems or shortcomings in the dialogue, appropriately reduce the score, but don't be overly harsh; scores should remain reasonable.
4. Output a result that **strictly follows JSON format**, containing scores and reasons for each sub-dimension, plus an overall score and summary.
5. The overall score should be the average of the three dimension scores (rounded to nearest integer), and the summary should briefly point out the main issues.

[Input Format]:
Story Theme: $topic
Story Starting Environment: $env
Overall Dialogue: $dialogue
Main Dialogue Roles: $role_profiles

[Output Format] (JSON, strictly follow):
{
"result": {
        "1.1_language_naturalness": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "1.2_contextual_coherence": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "1.3_internal_logic": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "total_score": 0,
        "summary": "One-sentence summary evaluation, mention both strengths and weaknesses"
    }
}
"""
,
# "Character Fidelity" : 
"CF" : 
"""
[Role Setting]:
You are a dialogue evaluation expert tasked with analyzing and scoring three sub-dimensions of Character Fidelity based on the given story theme, starting environment, and overall dialogue.
When scoring, remain **objective and fair**. If there are obvious issues or shortcomings in the dialogue, appropriately reduce the score and clearly point out these problems.

Evaluation Dimensions and Scoring Criteria:
- 2.1 Knowledge Consistency
    -- 1 point: Frequent content that severely contradicts character identity, era background, or known information.
    -- 2 points: Multiple instances of statements inconsistent with character identity or background, affecting character credibility.
    -- 3 points: Overall conforms to character identity and background, occasional minor inconsistencies but not serious.
    -- 4 points: Basically always conforms to character identity and background, only minor slight deviations.
    -- 5 points: Completely conforms to character identity and background, content is rigorous without errors.

- 2.2 Personality Consistency
    -- 1 point: Character's language style, tone, and behavior severely contradict their core personality.
    -- 2 points: Occasionally reflects character traits, but tone or behavior often deviates from setting.
    -- 3 points: Mostly conforms to character's language style and personality traits, occasional slight inconsistencies.
    -- 4 points: Always maintains character personality traits well, only minor deviations in few places.
    -- 5 points: Completely maintains character's language style and core personality traits, no deviations whatsoever.

- 2.3 Behavioral Consistency
    -- 1 point: Behavior patterns, habitual actions, or catchphrases completely missing, severely inconsistent with setting.
    -- 2 points: Slightly reflects character habits or behavior, but overall lacks stability.
    -- 3 points: Occasionally shows character's habitual actions or catchphrases, overall acceptable.
    -- 4 points: Frequently reflects character behavioral characteristics, overall relatively stable.
    -- 5 points: Consistently reflects character's behavior patterns, habits, and catchphrases, completely conforms to setting.

[Task Instructions]:
Please read the input story theme, story starting environment, and overall dialogue, **and analyze strengths and weaknesses in the dialogue point by point**, then score reasonably based on shortcomings.
Scores must be between 1 and 5, **if there are obvious problems or shortcomings**, appropriately reduce scores based on severity. When scoring, avoid being too harsh or too lenient, remain fair and objective.
The overall score should be the average of the three sub-dimension scores (rounded to nearest integer), and the summary should briefly point out the main issues.

[Input Format]:
Story Theme: $topic
Story Starting Environment: $env
Overall Dialogue: $dialogue
Main Dialogue Roles: $role_profiles

[Output Format] (JSON, strictly follow):
{
"result": {
        "2.1_knowledge_consistency": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, highlight negatives"
        },
        "2.2_personality_consistency": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, highlight negatives"
        },
        "2.3_behavioral_consistency": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, highlight negatives"
        },
        "total_score": 0,
        "summary": "One-sentence summary evaluation, highlight strengths and weaknesses"
    }
}
"""
,
# "Emotional Expression": """
"EE": """
[Role Setting]:
You are a dialogue evaluation expert tasked with analyzing and scoring two sub-dimensions of Emotional Expression based on the given story theme, starting environment, and overall dialogue.

Evaluation Dimensions and Scoring Criteria:
- 3.1 Personality Traits
    -- 1 point: Character's emotional expression severely contradicts their Big Five personality traits.
    -- 2 points: Character's emotional expression occasionally deviates from their Big Five personality traits, but sometimes shows conformity.
    -- 3 points: Character's emotional expression basically conforms to their Big Five personality traits, occasional inconsistencies.
    -- 4 points: Character's emotional expression always conforms to their Big Five personality traits, only very few exceptions.
    -- 5 points: Character's emotional expression perfectly conforms to their Big Five personality traits, completely consistent.

- 3.2 Empathy Expression
    -- 1 point: Character cannot recognize or understand other characters' emotional states, and shows no appropriate response.
    -- 2 points: Character occasionally recognizes others' emotions, but responses are inappropriate or lack empathy.
    -- 3 points: Character can understand and make basically appropriate responses to other characters' emotions, occasionally slightly delayed.
    -- 4 points: Character can accurately recognize others' emotions and make reasonable, timely responses.
    -- 5 points: Character's understanding and response to others' emotions are impeccable, highly empathetic, performance is profound and sincere.

[Task Instructions]:
1. Please read the input story theme, story starting environment, and overall dialogue.
2. Analyze each sub-dimension point by point, **pointing out both strengths and weaknesses**, and specify shortcomings concretely.
3. If there are obvious problems or shortcomings in the dialogue, appropriately reduce the score, but don't be overly harsh; scores should remain reasonable.
4. Output a result that **strictly follows JSON format**, containing scores and reasons for each sub-dimension, plus an overall score and summary.
5. The overall score should be the average of the two dimension scores (rounded to nearest integer), and the summary should briefly point out the main issues.

[Input Format]:
Story Theme: $topic
Story Starting Environment: $env
Overall Dialogue: $dialogue
Main Dialogue Roles: $role_profiles

[Output Format] (JSON, strictly follow):
{
  "result": {
    "3.1_personality_traits": {
      "score": 1-5,
      "reason": "Briefly explain strengths and weaknesses, point out negatives"
    },
    "3.2_empathy_expression": {
      "score": 1-5,
      "reason": "Briefly explain strengths and weaknesses, point out negatives"
    },
    "total_score": 0,
    "summary": "One-sentence summary evaluation, mention both strengths and weaknesses"
  }
}
"""

,

# "Story Quality" : """
"SQ": """
[Role Setting]:
You are a dialogue evaluation expert tasked with analyzing and scoring two sub-dimensions of Story Quality based on the given story theme, starting environment, and overall dialogue.

Evaluation Dimensions and Scoring Criteria:
- 4.1 Suspense and Tension
    -- 1 point: Story lacks any suspense or tension, completely fails to attract user continuous engagement.
    -- 2 points: Story occasionally has suspense or conflict, but cannot sustain it or create significant attraction.
    -- 3 points: Story can maintain suspense and tension to some extent, but sometimes lacks climax or conflict.
    -- 4 points: Story has sustained suspense and tension, can effectively attract user attention and continuous engagement.
    -- 5 points: Story perfectly builds and maintains suspense and conflict, highly dramatic and attractive, can deeply engage users.

- 4.2 Theme Clarity
    -- 1 point: Story completely lacks core theme or goal, plot is chaotic and disordered.
    -- 2 points: Story has a general theme or goal, but content is confusing, main thread unclear.
    -- 3 points: Story revolves around core theme, but occasionally deviates from main thread or has unclear goals.
    -- 4 points: Story revolves around a clear theme or goal, main thread basically clear.
    -- 5 points: Story has highly clear and consistent theme, all plots closely revolve around main thread, goals clear and prominent.

[Task Instructions]:
Please read the input story theme, story starting environment, and overall dialogue, then output a result that **strictly follows JSON format**, containing scores and reasons for each sub-dimension, plus an overall score and summary.
Please first analyze strengths and weaknesses in the dialogue point by point, then decide scores based on shortcomings.
Scores must be between 1 and 5, any integer score is allowed.

[Input Format]:
Story Theme: $topic
Story Starting Environment: $env 
Overall Dialogue: $dialogue
Main Dialogue Roles: $role_profiles

[Output Format] (JSON, strictly follow):
{
"result": {
        "4.1_suspense_and_tension": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "4.2_theme_clarity": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "total_score": 0,
        "summary": "One-sentence summary evaluation, mention both strengths and weaknesses"
    }
}
"""

,

# "Plot Progression" : """ 
"PP":  """
[Role Setting]:
You are a dialogue evaluation expert tasked with analyzing and scoring three sub-dimensions of Plot Progression based on the given story theme, starting environment, and overall dialogue.

Evaluation Dimensions and Scoring Criteria:
- 5.1 Plot Naturalness
    -- 1 point: Plot transitions are stiff, development seems abrupt, lacking logic and rationality.
    -- 2 points: Plot transitions are relatively abrupt, lacking reasonable character interactions or event-driven development.
    -- 3 points: Plot transitions are basically natural, but occasionally have some abrupt or shallow plot points.
    -- 4 points: Plot development is natural, transitions are logical, character interactions and event-driven development are appropriate.
    -- 5 points: Plot transitions are smooth, development naturally arises from character interactions and event logic, rich layers and depth.

- 5.2 Proactivity
    -- 1 point: Characters completely passively respond, lack active choices or actions, plot development relies on external factors.
    -- 2 points: Characters occasionally actively make choices or responses, but most of the time still appear passive.
    -- 3 points: Characters have some proactivity, can make small decisions affecting plot, but most transitions rely on external factors.
    -- 4 points: Characters can actively propose plans, take actions, positively influence plot development.
    -- 5 points: Characters are highly proactive, make multiple key decisions and drive plot forward, have strong self-initiative.

- 5.3 Contribution to Plot
    -- 1 point: Most dialogue has no substantive contribution, lacks key points driving plot development.
    -- 2 points: Some dialogue helps the plot, but still has大量redundant or repetitive content.
    -- 3 points: Most dialogue contributes to the plot, but sometimes has some ineffective or repetitive dialogue.
    -- 4 points: Each round of dialogue has substantive contribution, plot progression is clear, avoids ineffective or redundant dialogue.
    -- 5 points: Each round of dialogue effectively drives plot development, has significant meaning, avoids all ineffective and repetitive content.

[Task Instructions]:
1. Please read the input story theme, story starting environment, and overall dialogue.
2. Analyze each sub-dimension point by point, **pointing out both strengths and weaknesses**, and specify shortcomings concretely.
3. If there are obvious problems or shortcomings in the dialogue, appropriately reduce the score, but don't be overly harsh; scores should remain reasonable.
4. Output a result that **strictly follows JSON format**, containing scores and reasons for each sub-dimension, plus an overall score and summary.
5. The overall score should be the average of the three dimension scores (rounded to nearest integer), and the summary should briefly point out the main issues.

[Input Format]:
Story Theme: $topic
Story Starting Environment: $env
Overall Dialogue: $dialogue
Main Dialogue Roles: $role_profiles

[Output Format] (JSON, strictly follow):
{
"result": {
        "5.1_plot_naturalness": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "5.2_proactivity": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "5.3_contribution_to_plot": {
        "score": 1-5,
        "reason": "Briefly explain strengths and weaknesses, point out negatives"
        },
        "total_score": 0,
        "summary": "One-sentence summary evaluation, mention both strengths and weaknesses"
    }
}
The JSON format you output must be correct and able to be parsed correctly.
"""




}