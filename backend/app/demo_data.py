"""
Clearly labelled Demonstration Mode sample data.

IMPORTANT: This module is ONLY used when the user selects Demonstration Mode
or when required live API keys (GEMINI_API_KEY / YOUTUBE_API_KEY) are not configured.
It never impersonates live YouTube search results or verified factual claims.
"""

from typing import Any

DEMO_DISCLOSURE = (
    "DEMONSTRATION MODE: Generated from clearly labelled sample curriculum data. "
    "Configure GEMINI_API_KEY and YOUTUBE_API_KEY in backend/.env for live AI research & YouTube playback."
)


def _photosynthesis_banana_demo() -> dict[str, Any]:
    subtopics = [
        {
            "order_index": 1,
            "title": "Introduction to photosynthesis",
            "description": "What photosynthesis is, why plants depend on it, and the overall chemical equation.",
            "difficulty": "beginner",
            "search_query": "introduction to photosynthesis explained biology",
            "key_concepts": ["Light energy to chemical energy", "Autotrophs", "6CO2 + 6H2O -> C6H12O6 + 6O2"],
            "is_covered": True,
        },
        {
            "order_index": 2,
            "title": "Chlorophyll and chloroplasts",
            "description": "Inside leaf cells: how chloroplasts house chlorophyll pigments that absorb light.",
            "difficulty": "beginner",
            "search_query": "chlorophyll and chloroplasts structure function explained",
            "key_concepts": ["Thylakoid membranes", "Stroma", "Red and blue light absorption"],
            "is_covered": True,
        },
        {
            "order_index": 3,
            "title": "Importance of sunlight",
            "description": "How light-dependent reactions capture photons to produce ATP and NADPH.",
            "difficulty": "intermediate",
            "search_query": "light dependent reactions photosynthesis sunlight ATP NADPH",
            "key_concepts": ["Photolysis of water", "ATP synthesis", "Oxygen release"],
            "is_covered": True,
        },
        {
            "order_index": 4,
            "title": "Water absorption in banana plants",
            "description": "How fibrous banana roots absorb soil water and transport it via xylem up the pseudostem.",
            "difficulty": "intermediate",
            "search_query": "water transport xylem banana plant roots absorption",
            "key_concepts": ["Fibrous root system", "Xylem transport", "Pseudostem water storage"],
            "is_covered": True,
        },
        {
            "order_index": 5,
            "title": "Carbon dioxide absorption",
            "description": "Gas exchange through stomata on banana leaves and regulation of transpiration.",
            "difficulty": "intermediate",
            "search_query": "stomata carbon dioxide absorption leaf gas exchange",
            "key_concepts": ["Guard cells", "Stomatal conductance", "Diffusion into mesophyll"],
            "is_covered": True,
        },
        {
            "order_index": 6,
            "title": "Glucose production",
            "description": "The Calvin cycle: fixing carbon dioxide into glucose inside the chloroplast stroma.",
            "difficulty": "advanced",
            "search_query": "calvin cycle glucose production photosynthesis explained",
            "key_concepts": ["Carbon fixation (RuBisCO)", "G3P synthesis", "Energy storage as starch"],
            "is_covered": True,
        },
        {
            "order_index": 7,
            "title": "Photosynthesis in banana plants specifically",
            "description": "Unique adaptations of Musa species: giant broad leaves, leaf tearing against wind, and fruit filling.",
            "difficulty": "advanced",
            "search_query": "banana plant Musa leaf photosynthesis adaptations tropical",
            "key_concepts": ["High surface area leaves", "Wind-split leaf strips", "Sugar translocation to banana bunch"],
            "is_covered": True,
        },
    ]

    segments = [
        {
            "order_index": 1,
            "subtopic_title": "Introduction to photosynthesis",
            "chapter_title": "What Is Photosynthesis?",
            "difficulty": "beginner",
            "video_id": "DEMO-PS-01",
            "video_title": "[DEMO SAMPLE] Core Biology: Introduction to Photosynthesis",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=introduction+to+photosynthesis+explained",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 130,
            "end_seconds": 330,
            "duration_seconds": 200,
            "summary": "Photosynthesis is the biochemical process by which plants convert light energy, water, and carbon dioxide into glucose and oxygen.",
            "key_points": [
                "Plants act as producers (autotrophs) at the base of ecosystems.",
                "Equation: 6CO2 + 6H2O + light -> C6H12O6 + 6O2.",
                "Oxygen released during photosynthesis supports aerobic life.",
            ],
            "transcript_snippet": "Photosynthesis transforms solar energy into stored chemical energy inside glucose molecules using water absorbed by roots and carbon dioxide taken in through leaves.",
            "relevance_score": 94.0,
            "score_breakdown": {
                "semantic_relevance": 96,
                "educational_coverage": 94,
                "explanation_quality": 93,
                "source_credibility": 90,
                "content_uniqueness": 92,
            },
            "selection_status": "selected",
            "transition_note": "Lesson introduction — building the foundational concept first.",
            "is_demo": True,
        },
        {
            "order_index": 2,
            "subtopic_title": "Chlorophyll and chloroplasts",
            "chapter_title": "Inside the Leaf: Chlorophyll & Chloroplasts",
            "difficulty": "beginner",
            "video_id": "DEMO-PS-02",
            "video_title": "[DEMO SAMPLE] Cell Organelles: Chloroplasts & Pigments",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=chlorophyll+and+chloroplasts+explained",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 80,
            "end_seconds": 280,
            "duration_seconds": 200,
            "summary": "Chloroplasts are specialized organelles inside leaf mesophyll cells. Their green pigment chlorophyll absorbs blue and red wavelengths while reflecting green.",
            "key_points": [
                "Thylakoids stack into grana where light reactions occur.",
                "The fluid stroma surrounds grana and hosts the Calvin cycle.",
                "Chlorophyll-a is the primary light-capturing pigment.",
            ],
            "transcript_snippet": "Zooming inside a plant cell reveals green oval chloroplasts packed with chlorophyll pigments arranged inside flattened discs called thylakoids.",
            "relevance_score": 92.5,
            "score_breakdown": {
                "semantic_relevance": 95,
                "educational_coverage": 91,
                "explanation_quality": 92,
                "source_credibility": 90,
                "content_uniqueness": 90,
            },
            "selection_status": "selected",
            "transition_note": "Builds on the overall equation by showing the microscopic site where light is captured.",
            "is_demo": True,
        },
        {
            "order_index": 3,
            "subtopic_title": "Importance of sunlight",
            "chapter_title": "Capturing Sunlight: Light-Dependent Reactions",
            "difficulty": "intermediate",
            "video_id": "DEMO-PS-03",
            "video_title": "[DEMO SAMPLE] Light-Dependent Reactions Explained",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=light+dependent+reactions+photosynthesis",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 180,
            "end_seconds": 400,
            "duration_seconds": 220,
            "summary": "Sunlight excites electrons in chlorophyll, splitting water molecules (photolysis) to release oxygen and generating energy carriers ATP and NADPH.",
            "key_points": [
                "Photolysis splits H2O into O2, protons (H+), and electrons.",
                "ATP and NADPH carry chemical energy to the next stage.",
                "Bright tropical sunlight powers high photosynthetic rates in banana leaves.",
            ],
            "transcript_snippet": "When photons strike photosystem II, electrons jump to higher energy states, driving water splitting and creating ATP and NADPH.",
            "relevance_score": 91.0,
            "score_breakdown": {
                "semantic_relevance": 93,
                "educational_coverage": 90,
                "explanation_quality": 91,
                "source_credibility": 88,
                "content_uniqueness": 90,
            },
            "selection_status": "selected",
            "transition_note": "Now that we know where chlorophyll sits, we follow how sunlight excites it.",
            "is_demo": True,
        },
        {
            "order_index": 4,
            "subtopic_title": "Water absorption in banana plants",
            "chapter_title": "Water Transport in Banana Roots & Pseudostem",
            "difficulty": "intermediate",
            "video_id": "DEMO-PS-04",
            "video_title": "[DEMO SAMPLE] Plant Transport: Water Uptake in Tropical Plants",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=xylem+water+transport+banana+plant",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 95,
            "end_seconds": 295,
            "duration_seconds": 200,
            "summary": "Banana plants are giant herbs with a fibrous shallow root system and a water-rich pseudostem formed by tightly packed leaf sheaths that deliver water to huge leaves.",
            "key_points": [
                "Roots absorb water from soil via osmosis through root hairs.",
                "Xylem vessels pull water upward through transpirational pull.",
                "High soil moisture is critical because broad banana leaves lose water quickly.",
            ],
            "transcript_snippet": "Unlike woody trees, a banana plant's trunk is actually a pseudostem composed of overlapping leaf sheaths that channel water straight into the canopy.",
            "relevance_score": 90.2,
            "score_breakdown": {
                "semantic_relevance": 92,
                "educational_coverage": 89,
                "explanation_quality": 89,
                "source_credibility": 88,
                "content_uniqueness": 92,
            },
            "selection_status": "selected",
            "transition_note": "Connects the light reaction's need for water directly to banana plant anatomy.",
            "is_demo": True,
        },
        {
            "order_index": 5,
            "subtopic_title": "Carbon dioxide absorption",
            "chapter_title": "Stomata & Carbon Dioxide Intake",
            "difficulty": "intermediate",
            "video_id": "DEMO-PS-05",
            "video_title": "[DEMO SAMPLE] Stomata, Guard Cells & Gas Exchange",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=stomata+carbon+dioxide+absorption",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 60,
            "end_seconds": 250,
            "duration_seconds": 190,
            "summary": "Microscopic pores called stomata open and close via guard cells to let carbon dioxide diffuse inside the banana leaf while limiting excessive water loss.",
            "key_points": [
                "Guard cells swell with water to open stomata during daylight.",
                "CO2 diffuses through stomata into air spaces around mesophyll cells.",
                "During water stress, banana stomata close to protect the plant.",
            ],
            "transcript_snippet": "Every leaf balances two competing needs: letting carbon dioxide in for photosynthesis while keeping precious water vapor inside.",
            "relevance_score": 89.5,
            "score_breakdown": {
                "semantic_relevance": 91,
                "educational_coverage": 89,
                "explanation_quality": 88,
                "source_credibility": 88,
                "content_uniqueness": 90,
            },
            "selection_status": "selected",
            "transition_note": "Pairs water supply with carbon dioxide intake—the two raw materials entering the leaf.",
            "is_demo": True,
        },
        {
            "order_index": 6,
            "subtopic_title": "Glucose production",
            "chapter_title": "The Calvin Cycle: Making Glucose",
            "difficulty": "advanced",
            "video_id": "DEMO-PS-06",
            "video_title": "[DEMO SAMPLE] Calvin Cycle & Sugar Synthesis",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=calvin+cycle+glucose+production+explained",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 110,
            "end_seconds": 330,
            "duration_seconds": 220,
            "summary": "Using ATP and NADPH from sunlight, the enzyme RuBisCO fixes CO2 inside the stroma to synthesize glucose and sucrose for plant growth and fruit energy.",
            "key_points": [
                "Three stages: Carbon fixation, Reduction, Regeneration.",
                "RuBisCO attaches CO2 to a 5-carbon molecule (RuBP).",
                "Glucose is converted to starch or transported as sucrose via phloem.",
            ],
            "transcript_snippet": "Now the cell spends the ATP and NADPH earned in sunlight to assemble carbon dioxide molecules into energy-rich three-carbon sugars.",
            "relevance_score": 93.0,
            "score_breakdown": {
                "semantic_relevance": 95,
                "educational_coverage": 93,
                "explanation_quality": 92,
                "source_credibility": 90,
                "content_uniqueness": 91,
            },
            "selection_status": "selected",
            "transition_note": "Combines sunlight energy, water-derived electrons, and CO2 to produce sugar.",
            "is_demo": True,
        },
        {
            "order_index": 7,
            "subtopic_title": "Photosynthesis in banana plants specifically",
            "chapter_title": "Banana Plant Adaptations & Fruit Filling",
            "difficulty": "advanced",
            "video_id": "DEMO-PS-07",
            "video_title": "[DEMO SAMPLE] Tropical Botany: Musa (Banana) Leaf Physiology",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": "https://www.youtube.com/results?search_query=banana+plant+leaf+photosynthesis+adaptations",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 45,
            "end_seconds": 245,
            "duration_seconds": 200,
            "summary": "Banana plants (Musa spp.) produce massive paddle-shaped leaves that maximize light capture. Natural wind-splitting reduces drag while preserving photosynthetic area, fueling large bunches of carbohydrate-rich fruit.",
            "key_points": [
                "Musa species use the C3 photosynthetic pathway with high leaf area index.",
                "Torn leaf strips allow wind to pass through and reduce heat stress.",
                "Phloem transports synthesized sucrose directly to developing banana hands.",
            ],
            "transcript_snippet": "Look at a mature banana leaf in a breezy orchard: those neat tears aren't damage—they're an adaptation helping huge leaves harvest sunlight without snapping the stem.",
            "relevance_score": 94.8,
            "score_breakdown": {
                "semantic_relevance": 97,
                "educational_coverage": 95,
                "explanation_quality": 93,
                "source_credibility": 91,
                "content_uniqueness": 95,
            },
            "selection_status": "selected",
            "transition_note": "Synthesizes every concept specifically for banana plants from root to ripening fruit.",
            "is_demo": True,
        },
    ]

    candidates = [
        {
            "subtopic_title": s["subtopic_title"],
            "video_id": s["video_id"],
            "title": s["video_title"],
            "channel_name": s["channel_name"],
            "url": s["video_url"],
            "thumbnail_url": "",
            "duration_seconds": s["duration_seconds"] + 160,
            "description": s["summary"],
            "language": "en",
            "source_type": "demo_sample",
            "embeddable": False,
            "has_transcript": True,
            "transcript_excerpt": s["transcript_snippet"],
            "status": "selected",
            "rejection_reason": "",
            "score_total": s["relevance_score"],
            "score_breakdown": s["score_breakdown"],
            "evaluation_notes": "Sample selected item in Demonstration Mode (illustrates weighted scoring).",
            "accuracy_disclaimer": "DEMO SAMPLE: Scores are illustrative placeholders. Connect live APIs for real video scoring.",
        }
        for s in segments
    ]
    # Add realistic rejected & needs-review sample candidates so UI filtering is clear
    candidates.extend(
        [
            {
                "subtopic_title": "Introduction to photosynthesis",
                "video_id": "DEMO-REJ-01",
                "title": "[DEMO REJECTED] Funny Banana Smoothie Vlog Challenge!",
                "channel_name": "Demo Entertainment Example",
                "url": "https://www.youtube.com",
                "thumbnail_url": "",
                "duration_seconds": 420,
                "description": "Entertainment challenge video containing the keyword 'banana'.",
                "language": "en",
                "source_type": "demo_sample",
                "embeddable": False,
                "has_transcript": False,
                "transcript_excerpt": "",
                "status": "rejected",
                "rejection_reason": "Entertainment content; lacks educational explanation of photosynthesis.",
                "score_total": 14.5,
                "score_breakdown": {
                    "semantic_relevance": 10,
                    "educational_coverage": 5,
                    "explanation_quality": 20,
                    "source_credibility": 30,
                    "content_uniqueness": 30,
                },
                "evaluation_notes": "Keyword match only ('banana'); rejected by relevance filter.",
                "accuracy_disclaimer": "DEMO SAMPLE illustrating how irrelevant entertainment videos are filtered out.",
            },
            {
                "subtopic_title": "Carbon dioxide absorption",
                "video_id": "DEMO-REV-01",
                "title": "[DEMO REVIEW] Leaf Microscopy (No Captions Available)",
                "channel_name": "Demo Lab Example",
                "url": "https://www.youtube.com",
                "thumbnail_url": "",
                "duration_seconds": 310,
                "description": "Visual microscopy clip with limited metadata and no transcript.",
                "language": "en",
                "source_type": "demo_sample",
                "embeddable": False,
                "has_transcript": False,
                "transcript_excerpt": "",
                "status": "needs_review",
                "rejection_reason": "",
                "score_total": 62.0,
                "score_breakdown": {
                    "semantic_relevance": 70,
                    "educational_coverage": 55,
                    "explanation_quality": 60,
                    "source_credibility": 65,
                    "content_uniqueness": 50,
                },
                "evaluation_notes": "Marked for review: transcript unavailable, cannot verify full concept coverage.",
                "accuracy_disclaimer": "DEMO SAMPLE illustrating honest uncertainty handling when captions are missing.",
            },
        ]
    )

    notes_content = {
        "revision_summary": (
            "Photosynthesis in banana plants (Musa spp.) follows the C3 pathway: roots absorb water up the "
            "pseudostem, stomata take in CO2, chlorophyll in chloroplasts captures sunlight to generate ATP/NADPH "
            "(releasing O2), and the Calvin cycle converts CO2 into glucose/sucrose to fuel rapid tropical growth "
            "and starch-rich banana fruit."
        ),
        "definitions": [
            {"term": "Photosynthesis", "definition": "Process converting light energy, CO2, and water into glucose and oxygen."},
            {"term": "Chloroplast", "definition": "Plant organelle housing thylakoids (light reactions) and stroma (Calvin cycle)."},
            {"term": "Chlorophyll", "definition": "Green pigment absorbing red/blue light wavelengths to initiate electron flow."},
            {"term": "Pseudostem", "definition": "False trunk of a banana plant formed from tightly wrapped overlapping leaf sheaths."},
            {"term": "Stomata", "definition": "Adjustable leaf pores controlled by guard cells for CO2 intake and transpiration."},
            {"term": "RuBisCO", "definition": "Key Calvin cycle enzyme responsible for fixing atmospheric CO2."},
        ],
        "formulas": [
            {
                "formula": "6 CO2 + 6 H2O + Light Energy -> C6H12O6 + 6 O2",
                "explanation": "Balanced overall equation for oxygenic photosynthesis.",
            },
            {
                "formula": "2 H2O + Light -> O2 + 4 H+ + 4 e-",
                "explanation": "Photolysis of water inside thylakoid membranes during light-dependent reactions.",
            },
        ],
        "chapters": [
            {
                "title": s["chapter_title"],
                "summary": s["summary"],
                "key_points": s["key_points"],
                "examples": [
                    "In a sunlit banana plantation, broad leaves capture maximum solar radiation while shallow roots rely on consistent irrigation."
                ]
                if i == 6
                else [f"Directly links to mastering '{s['subtopic_title']}'."],
            }
            for i, s in enumerate(segments)
        ],
    }

    mcqs = [
        {
            "id": 1,
            "question": "Which organelle is the primary site of photosynthesis in banana leaves?",
            "options": ["Mitochondria", "Chloroplast", "Ribosome", "Nucleus"],
            "correct_index": 1,
            "explanation": "Chloroplasts contain chlorophyll pigments and the machinery for both light reactions and the Calvin cycle.",
            "chapter": "Inside the Leaf: Chlorophyll & Chloroplasts",
        },
        {
            "id": 2,
            "question": "What is the main source of the oxygen gas released during photosynthesis?",
            "options": ["Carbon dioxide", "Glucose breakdown", "Photolysis of water (H2O)", "Soil nitrogen"],
            "correct_index": 2,
            "explanation": "Light-dependent reactions split water molecules to release O2, protons, and electrons.",
            "chapter": "Capturing Sunlight: Light-Dependent Reactions",
        },
        {
            "id": 3,
            "question": "How is a banana plant's 'trunk' structurally classified?",
            "options": ["Woody hardwood trunk", "Pseudostem made of overlapping leaf sheaths", "Hollow bamboo culm", "Taproot extension"],
            "correct_index": 1,
            "explanation": "Banana plants are giant herbs whose pseudostem transports water up through xylem inside packed leaf sheaths.",
            "chapter": "Water Transport in Banana Roots & Pseudostem",
        },
        {
            "id": 4,
            "question": "Through which structures does carbon dioxide enter the banana leaf?",
            "options": ["Root hairs", "Phloem tubes", "Stomata regulated by guard cells", "Fruit peel"],
            "correct_index": 2,
            "explanation": "CO2 diffuses into leaf air spaces through stomatal pores opened by turgid guard cells.",
            "chapter": "Stomata & Carbon Dioxide Intake",
        },
        {
            "id": 5,
            "question": "Which enzyme fixes carbon dioxide during the Calvin cycle?",
            "options": ["Amylase", "RuBisCO", "DNA Polymerase", "Catalase"],
            "correct_index": 1,
            "explanation": "RuBisCO catalyzes the attachment of CO2 to RuBP inside the chloroplast stroma.",
            "chapter": "The Calvin Cycle: Making Glucose",
        },
        {
            "id": 6,
            "question": "Why do banana leaves naturally split into strips in windy environments?",
            "options": [
                "To kill chloroplasts in the leaf",
                "To reduce wind drag and heat stress while keeping photosynthetic surface area",
                "To prevent CO2 absorption",
                "To stop water transport in xylem",
            ],
            "correct_index": 1,
            "explanation": "Wind tearing preserves leaf area for sunlight capture while preventing the giant leaf blade from snapping.",
            "chapter": "Banana Plant Adaptations & Fruit Filling",
        },
    ]

    short_answers = [
        {
            "id": 1,
            "question": "Write the balanced chemical equation for photosynthesis and identify the reactants and products.",
            "sample_answer": "6CO2 + 6H2O + light energy -> C6H12O6 + 6O2. Reactants: carbon dioxide and water. Products: glucose and oxygen.",
            "chapter": "What Is Photosynthesis?",
        },
        {
            "id": 2,
            "question": "Explain the roles of ATP and NADPH in connecting light-dependent reactions to the Calvin cycle.",
            "sample_answer": "Light reactions convert solar energy into chemical energy stored in ATP and NADPH, which the Calvin cycle then uses to reduce CO2 into glucose.",
            "chapter": "Capturing Sunlight: Light-Dependent Reactions",
        },
        {
            "id": 3,
            "question": "Why are banana plants especially sensitive to drought despite storing water in their pseudostem?",
            "sample_answer": "They have shallow fibrous roots and massive leaf surface areas with high transpiration rates; prolonged water stress closes stomata and reduces CO2 uptake.",
            "chapter": "Water Transport in Banana Roots & Pseudostem",
        },
        {
            "id": 4,
            "question": "How does glucose produced in banana leaves end up inside the edible banana fruit?",
            "sample_answer": "Glucose is converted into transportable sucrose and moved through phloem vessels (translocation) to the developing banana bunch, where it is stored as starch.",
            "chapter": "Banana Plant Adaptations & Fruit Filling",
        },
    ]

    return {
        "topic": "Photosynthesis in banana tree",
        "title": "Photosynthesis in Banana Plants: Complete Guided Lesson",
        "summary": (
            "Master photosynthesis from core cellular biology to the unique tropical adaptations of banana plants (Musa spp.) — "
            "covering chlorophyll, sunlight, water transport in the pseudostem, stomata, the Calvin cycle, and fruit sugar filling."
        ),
        "difficulty_range": "Beginner to Advanced",
        "subtopics": subtopics,
        "segments": segments,
        "candidates": candidates,
        "notes_content": notes_content,
        "mcqs": mcqs,
        "short_answers": short_answers,
    }


def build_demo_lesson_payload(topic: str) -> dict[str, Any]:
    """Return a clearly labelled Demonstration Mode lesson for any topic."""
    clean = topic.strip()
    low = clean.lower()
    if "photosynthesis" in low or "banana" in low:
        return _photosynthesis_banana_demo()

    # Generic clearly-labelled demo scaffold for any other topic
    subtopics = [
        {
            "order_index": 1,
            "title": f"Introduction to {clean}",
            "description": f"Core intuition, scope, and why {clean} matters.",
            "difficulty": "beginner",
            "search_query": f"{clean} introduction explained",
            "key_concepts": ["Core definition", "Why it matters", "Real-world context"],
            "is_covered": True,
        },
        {
            "order_index": 2,
            "title": f"Fundamental Principles of {clean}",
            "description": "Essential terminology and foundational building blocks.",
            "difficulty": "beginner",
            "search_query": f"{clean} fundamentals beginner guide",
            "key_concepts": ["Key terminology", "Core mechanism", "Prerequisites"],
            "is_covered": True,
        },
        {
            "order_index": 3,
            "title": f"How {clean} Works Step-by-Step",
            "description": "Intermediate walkthrough connecting each component.",
            "difficulty": "intermediate",
            "search_query": f"how {clean} works step by step",
            "key_concepts": ["Inputs & outputs", "Step-by-step flow", "Key relationships"],
            "is_covered": True,
        },
        {
            "order_index": 4,
            "title": f"Real-World Applications of {clean}",
            "description": "Practical case studies and applied examples.",
            "difficulty": "intermediate",
            "search_query": f"{clean} real world examples applications",
            "key_concepts": ["Practical case study", "Benefits & trade-offs", "Common use cases"],
            "is_covered": True,
        },
        {
            "order_index": 5,
            "title": f"Advanced Insights & Mastery of {clean}",
            "description": "Nuances, edge cases, and deeper synthesis.",
            "difficulty": "advanced",
            "search_query": f"{clean} advanced concepts explained",
            "key_concepts": ["Deep nuance", "Common misconceptions", "Synthesis"],
            "is_covered": True,
        },
    ]

    segments = [
        {
            "order_index": s["order_index"],
            "subtopic_title": s["title"],
            "chapter_title": s["title"],
            "difficulty": s["difficulty"],
            "video_id": f"DEMO-GEN-0{s['order_index']}",
            "video_title": f"[DEMO SAMPLE] {s['title']}",
            "channel_name": "EDUFLIX Sample Curriculum",
            "video_url": f"https://www.youtube.com/results?search_query={s['search_query'].replace(' ', '+')}",
            "thumbnail_url": "",
            "source_type": "demo_sample",
            "embeddable": False,
            "start_seconds": 60 * s["order_index"],
            "end_seconds": 60 * s["order_index"] + 180,
            "duration_seconds": 180,
            "summary": f"Sample demonstration chapter outline for '{s['title']}'. Add API keys in backend/.env to discover and analyse real YouTube videos for this topic.",
            "key_points": s["key_concepts"],
            "transcript_snippet": f"Demonstration placeholder for '{s['title']}'. Real captions will appear here when live YouTube discovery is enabled.",
            "relevance_score": 88.0 - s["order_index"],
            "score_breakdown": {
                "semantic_relevance": 90,
                "educational_coverage": 86,
                "explanation_quality": 85,
                "source_credibility": 80,
                "content_uniqueness": 88,
            },
            "selection_status": "needs_review",
            "transition_note": "Demonstration sequence step.",
            "is_demo": True,
        }
        for s in subtopics
    ]

    candidates = [
        {
            "subtopic_title": s["subtopic_title"],
            "video_id": s["video_id"],
            "title": s["video_title"],
            "channel_name": s["channel_name"],
            "url": s["video_url"],
            "thumbnail_url": "",
            "duration_seconds": 360,
            "description": s["summary"],
            "language": "en",
            "source_type": "demo_sample",
            "embeddable": False,
            "has_transcript": False,
            "transcript_excerpt": "",
            "status": "needs_review",
            "rejection_reason": "",
            "score_total": s["relevance_score"],
            "score_breakdown": s["score_breakdown"],
            "evaluation_notes": "Demonstration placeholder. Configure GEMINI_API_KEY and YOUTUBE_API_KEY for live research.",
            "accuracy_disclaimer": "DEMO SAMPLE: Placeholder structure only, not live video research.",
        }
        for s in segments
    ]

    return {
        "topic": clean,
        "title": f"{clean}: Sample Guided Lesson",
        "summary": (
            f"A clearly labelled Demonstration Mode lesson blueprint for '{clean}'. "
            "Configure GEMINI_API_KEY and YOUTUBE_API_KEY in backend/.env to run real AI research and embed live YouTube segments."
        ),
        "difficulty_range": "Beginner to Advanced",
        "subtopics": subtopics,
        "segments": segments,
        "candidates": candidates,
        "notes_content": {
            "revision_summary": f"Sample revision outline for {clean}. Connect live API keys for full AI-generated notes.",
            "definitions": [{"term": s["title"], "definition": s["description"]} for s in subtopics],
            "formulas": [],
            "chapters": [
                {
                    "title": s["title"],
                    "summary": s["description"],
                    "key_points": s["key_concepts"],
                    "examples": [f"Connect Gemini & YouTube APIs to generate grounded examples for {clean}."],
                }
                for s in subtopics
            ],
        },
        "mcqs": [
            {
                "id": 1,
                "question": f"[Demo Sample] Which learning order is best when studying {clean}?",
                "options": [
                    "Foundational concepts first, then mechanisms, then advanced applications",
                    "Advanced nuances before learning definitions",
                    "Randomly jumping between unrelated clips",
                    "Skipping prerequisites entirely",
                ],
                "correct_index": 0,
                "explanation": "EDUFLIX AI always structures lessons from beginner prerequisites to advanced mastery.",
                "chapter": f"Introduction to {clean}",
            }
        ],
        "short_answers": [
            {
                "id": 1,
                "question": f"[Demo Sample] Outline the main prerequisites you would study first to master {clean}.",
                "sample_answer": f"Start with definitions and core principles in 'Introduction to {clean}' before moving into step-by-step mechanisms.",
                "chapter": f"Introduction to {clean}",
            }
        ],
    }
