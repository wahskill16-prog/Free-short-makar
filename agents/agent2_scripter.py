"""Agent 2: Writes an original high-retention 5-scene Short script modeled on Agent 1's Competitor Viral Blueprint."""
import json
from agents.gemini_client import call_gemini_json

def write_script(brief: dict, mode_cfg: dict, style_cfg: dict, demo: bool = False) -> dict:
    if demo:
        return {
            "title": "Ye AI Phone Feature Sabko Shock Kar Raha Hai #shorts",
            "description": "2026 ke naye AI phone features jo sabse zyada viral ho rahe hain!\n\n#viral #tech #shorts #trending",
            "tags": ["viral", "ai", "tech", "shorts", "trending india"],
            "ig_caption": "Kya tumne ye feature try kiya? Comment mein batao! 👇 #viral #reels #techindia",
            "scenes": [
                {
                    "headline": "WAIT FOR THIS",
                    "spoken": "Kya aapko pata hai ab aapka phone bina internet ke bhi live translation kar sakta hai?",
                    "image_prompt": "glowing futuristic smartphone floating above an Indian city street at night with colorful light waves"
                },
                {
                    "headline": "OFFLINE AI BRAIN",
                    "spoken": "Naye chips mein chhota AI model seedha phone ke andar chalta hai, bina server ke.",
                    "image_prompt": "luminous microchip glowing like a miniature golden brain inside transparent glass smartphone"
                },
                {
                    "headline": "ZERO LAG",
                    "spoken": "Iska matlab zero delay aur aapka personal data kabhi cloud par nahi jata.",
                    "image_prompt": "shield of glowing light protecting a sleek phone while digital streams flow smoothly around it"
                },
                {
                    "headline": "GAME CHANGER",
                    "spoken": "Travel, study aur gaming sab kuch ek tap mein bahut fast hone wala hai.",
                    "image_prompt": "excited young creator holding glowing phone surrounded by floating holographic icons of travel and games"
                },
                {
                    "headline": "COMMENT BELOW",
                    "spoken": "Aap kaunsa phone use karte ho? Comment mein likho aur follow karo!",
                    "image_prompt": "dramatic glowing comment bubbles rising into a starry night sky above a sleek smartphone"
                }
            ]
        }

    prompt = f"""
You are Agent 2 (Viral Script & Visual Style Director).
Agent 1 (Competitor Viral Spy) analyzed top-performing competitor videos and handed you this Viral Blueprint:
{json.dumps(brief, indent=2, ensure_ascii=False)}

Target language & tone: {mode_cfg["language"]}
Visual art style: {style_cfg["label"]}
Brand signature: {mode_cfg["brand_name"]}
Ending CTA idea: {mode_cfg["cta"]}

Rules:
- Follow the winning viral_formula & pacing from Agent 1, while making the script 100% ORIGINAL (never copy any competitor word-for-word).
- Exactly 5 tightly paced scenes: 1) Scroll-stopping hook (first 2s), 2) Rising curiosity/context, 3) Surprise twist/core detail, 4) Emotional or mind-blown payoff, 5) High-engagement comment question + follow CTA.
- Total spoken words across all 5 scenes: 55 to 75 words MAX (punchy spoken rhythm).
- Every scene MUST have:
  - "headline": 2 to 4 bold UPPERCASE words
  - "spoken": natural spoken voiceover sentence(s)
  - "image_prompt": vivid English visual illustration prompt (10-18 words, concrete visual subject + mood; NO text/letters in image)
- Return strictly valid JSON with keys: "title" (<85 chars ending with " #shorts"), "description", "tags" (6-8 keywords), "ig_caption", "scenes".
"""
    data = call_gemini_json(prompt)
    if not isinstance(data.get("scenes"), list) or len(data["scenes"]) < 3:
        raise ValueError("Agent 2 did not return valid scenes array.")
    return data
