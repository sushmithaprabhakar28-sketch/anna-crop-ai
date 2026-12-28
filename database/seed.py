from werkzeug.security import generate_password_hash
from database.db import standalone_db, utc_now_iso


CROPS = [
    {
        "slug": "tomato",
        "name": "Tomato",
        "name_kn": "ಟೊಮ್ಯಾಟೊ",
        "scientific_name": "Solanum lycopersicum",
        "season": "Kharif & Rabi",
        "description": "High-value vegetable crop sensitive to fungal blights, viral leaf curl, and bacterial spots under humid canopies.",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    {
        "slug": "rice",
        "name": "Rice (Paddy)",
        "name_kn": "ಭತ್ತ",
        "scientific_name": "Oryza sativa",
        "season": "Kharif",
        "description": "Staple cereal vulnerable to blast, bacterial leaf blight, and sheath blight during warm wet flowering periods.",
        "image_url": "/static/images/sample-rice-blast.jpg",
    },
    {
        "slug": "potato",
        "name": "Potato",
        "name_kn": "ಆಲೂಗಡ್ಡೆ",
        "scientific_name": "Solanum tuberosum",
        "season": "Rabi",
        "description": "Cool-season tuber crop where early monitoring prevents rapid defoliation from late and early blights.",
        "image_url": "/static/images/sample-potato-late-blight.jpg",
    },
    {
        "slug": "maize",
        "name": "Maize (Corn)",
        "name_kn": "ಮೆಕ್ಕೆಜೋಳ",
        "scientific_name": "Zea mays",
        "season": "Kharif & Summer",
        "description": "Resilient grain crop affected by northern leaf blight, common rust, and gray leaf spot in dense plantings.",
        "image_url": "/static/images/sample-maize-rust.jpg",
    },
    {
        "slug": "chilli",
        "name": "Chilli Pepper",
        "name_kn": "ಮೆಣಸಿನಕಾಯಿ",
        "scientific_name": "Capsicum annuum",
        "season": "Kharif & Rabi",
        "description": "Commercial spice crop requiring vigilant scouting for anthracnose, leaf curl virus, and powdery mildew.",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    {
        "slug": "coffee",
        "name": "Coffee",
        "name_kn": "ಕಾಫಿ",
        "scientific_name": "Coffea arabica",
        "season": "Perennial",
        "description": "Shade-grown plantation crop monitored closely for coffee leaf rust and cercospora berry/leaf spot.",
        "image_url": "/static/images/sample-tomato-healthy.jpg",
    },
]

DISEASES = [
    # Tomato
    {
        "crop_slug": "tomato",
        "class_key": "Tomato___Early_blight",
        "name": "Early Blight",
        "name_kn": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ",
        "pathogen_type": "Fungal (Alternaria solani)",
        "severity": "Moderate",
        "is_healthy": 0,
        "summary": "A common fungal foliar disease creating concentric ring lesions on older leaves first, reducing photosynthetic capacity.",
        "symptoms": "Dark brown spots with concentric 'target-board' rings starting on lower, older leaves; surrounding yellow halo; premature leaf drop; sunken dark lesions on stems.",
        "causes": "Alternaria solani fungus surviving in crop debris and soil; spread by rain splash, overhead irrigation, wind, and warm humid weather (24–29°C).",
        "management": "Prune affected lower leaves immediately to improve airflow. Apply approved protectant fungicides such as mancozeb or chlorothalonil at labeled intervals, or copper-based organic sprays. Rotate bio-fungicides like Bacillus subtilis for preventive care.",
        "prevention": "Practice 3-year crop rotation avoiding solanaceous crops. Use drip irrigation instead of overhead watering. Mulch soil to stop splash transmission. Choose resistant varieties and maintain balanced nitrogen.",
        "optimal_conditions": "Warm (24–29°C) with frequent dew or intermittent rain.",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    {
        "crop_slug": "tomato",
        "class_key": "Tomato___Late_blight",
        "name": "Late Blight",
        "name_kn": "ತಡವಾದ ಅಂಗಮಾರಿ ರೋಗ",
        "pathogen_type": "Oomycete (Phytophthora infestans)",
        "severity": "Critical",
        "is_healthy": 0,
        "summary": "A fast-moving, destructive water mold infection that can collapse tomato foliage and fruit within days under cool wet weather.",
        "symptoms": "Large irregular pale-green to dark water-soaked patches on leaves; delicate white fuzzy growth on leaf undersides during morning humidity; firm brownish-bronze fruit blotches.",
        "causes": "Phytophthora infestans spores carried long distances by wind and rain during cool (12–22°C), cloudy, high-humidity (>85%) stretches.",
        "management": "Remove and bag severely infected plants away from the field—do not compost. Apply locally registered targeted fungicides (e.g., copper hydroxide preventively or systemic oomycete products per extension guidance) promptly.",
        "prevention": "Plant certified disease-free seedlings with generous spacing. Stake and prune foliage to speed morning drying. Monitor wet weather forecasts closely and scout field edges twice weekly.",
        "optimal_conditions": "Cool (12–22°C), overcast, RH > 85%.",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    {
        "crop_slug": "tomato",
        "class_key": "Tomato___Leaf_Curl_Virus",
        "name": "Tomato Leaf Curl Virus",
        "name_kn": "ಟೊಮ್ಯಾಟೊ ಎಲೆ ಮುದುರು ರೋಗ",
        "pathogen_type": "Viral (Begomovirus)",
        "severity": "High",
        "is_healthy": 0,
        "summary": "A whitefly-transmitted viral disease causing upward curling, yellowing, and severe stunting in young plants.",
        "symptoms": "Upward curling and cupping of young leaves; yellowing along leaf margins and between veins; brittle, leathery texture; stunted plant height and poor fruit set.",
        "causes": "Transmitted exclusively by silverleaf whitefly (Bemisia tabaci) feeding on infected weeds or neighboring host crops.",
        "management": "Rogue out heavily infected young plants early to lower virus load. Use yellow sticky traps to monitor whitefly counts. Apply neem oil or insecticidal soap sprays for vector suppression.",
        "prevention": "Grow virus-tolerant hybrids. Protect nurseries with 40-mesh insect-proof netting. Keep field borders free of host weeds and consider reflective mulches or barrier crops like maize.",
        "optimal_conditions": "Warm dry weather favoring rapid whitefly breeding (26–35°C).",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    {
        "crop_slug": "tomato",
        "class_key": "Tomato___Healthy",
        "name": "Healthy Tomato Leaf",
        "name_kn": "ಆರೋಗ್ಯಕರ ಟೊಮ್ಯಾಟೊ ಎಲೆ",
        "pathogen_type": "None",
        "severity": "None",
        "is_healthy": 1,
        "summary": "Foliage shows uniform vibrant green color, turgid structure, and no visible fungal, bacterial, or viral lesions.",
        "symptoms": "No spotting, chlorosis, curling, wilting, or underside mold observed.",
        "causes": "Balanced irrigation, good airflow, healthy soil nutrition, and effective scouting.",
        "management": "Continue regular weekly scouting, especially lower canopy leaves after rainfall.",
        "prevention": "Maintain drip irrigation, balanced NPK + calcium nutrition, clean pruning tools, and morning inspections.",
        "optimal_conditions": "20–27°C, well-drained soil, RH 50–70%.",
        "image_url": "/static/images/sample-tomato-healthy.jpg",
    },
    # Rice
    {
        "crop_slug": "rice",
        "class_key": "Rice___Blast",
        "name": "Rice Blast",
        "name_kn": "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ",
        "pathogen_type": "Fungal (Magnaporthe oryzae)",
        "severity": "Critical",
        "is_healthy": 0,
        "summary": "One of the most damaging rice diseases globally, attacking leaves, nodes, and panicle necks.",
        "symptoms": "Diamond or spindle-shaped lesions with whitish-gray centers and dark reddish-brown borders; lesions coalesce causing leaf drying; neck blast turns panicle base brown/black causing empty grains.",
        "causes": "Magnaporthe oryzae favored by excessive nitrogen fertilizer, cool nights with prolonged dew, dense planting, and moisture-stressed uplands.",
        "management": "Avoid extra top-dressing of nitrogen during active infection. Consult local extension services for timely tricyclazole or azoxystrobin application at booting/heading stage when risk is high.",
        "prevention": "Cultivate blast-resistant rice varieties. Split nitrogen doses carefully with adequate potassium and silicon. Maintain proper water level and remove infected straw after harvest.",
        "optimal_conditions": "Night temps 17–22°C, RH > 90%, prolonged leaf wetness.",
        "image_url": "/static/images/sample-rice-blast.jpg",
    },
    {
        "crop_slug": "rice",
        "class_key": "Rice___Bacterial_Leaf_Blight",
        "name": "Bacterial Leaf Blight",
        "name_kn": "ಭತ್ತದ ದುಂಡಾಣು ಎಲೆ ಅಂಗಮಾರಿ",
        "pathogen_type": "Bacterial (Xanthomonas oryzae)",
        "severity": "High",
        "is_healthy": 0,
        "summary": "A vascular bacterial disease producing wavy yellow-white drying streaks starting from leaf tips.",
        "symptoms": "Water-soaked stripes turning pale yellow to straw-colored with wavy margins progressing downward from leaf tips; milky bacterial ooze droplets visible in early morning dew.",
        "causes": "Wind-driven rain, storm damage, flooded nurseries, contaminated irrigation water, and high nitrogen rates.",
        "management": "Drain standing excess water temporarily where feasible. Pause nitrogen application until weather stabilizes. Apply recommended copper-based bactericide or bio-control agents as guided regionally.",
        "prevention": "Use certified disease-free seed and resistant cultivars. Avoid clipping seedling leaf tips before transplanting. Keep bunds weed-free.",
        "optimal_conditions": "Warm (25–34°C), strong winds, heavy monsoon rain.",
        "image_url": "/static/images/sample-rice-blast.jpg",
    },
    {
        "crop_slug": "rice",
        "class_key": "Rice___Healthy",
        "name": "Healthy Rice Leaf",
        "name_kn": "ಆರೋಗ್ಯಕರ ಭತ್ತದ ಎಲೆ",
        "pathogen_type": "None",
        "severity": "None",
        "is_healthy": 1,
        "summary": "Vigorous emerald rice blades with clean margins and strong erect tillering.",
        "symptoms": "Uniform green blade color, no spindle lesions, tip drying, or yellowing streaks.",
        "causes": "Balanced fertilization, clean seed stock, and proper water management.",
        "management": "Maintain recommended water depth and monitor tillers weekly through booting stage.",
        "prevention": "Continue split nitrogen scheduling, balanced potash, and periodic pest/disease walks.",
        "optimal_conditions": "22–32°C, steady sunlight, controlled irrigation.",
        "image_url": "/static/images/sample-tomato-healthy.jpg",
    },
    # Potato
    {
        "crop_slug": "potato",
        "class_key": "Potato___Late_blight",
        "name": "Potato Late Blight",
        "name_kn": "ಆಲೂಗಡ್ಡೆ ತಡವಾದ ಅಂಗಮಾರಿ",
        "pathogen_type": "Oomycete (Phytophthora infestans)",
        "severity": "Critical",
        "is_healthy": 0,
        "summary": "Aggressive foliar and tuber blight capable of spreading rapidly across humid potato fields.",
        "symptoms": "Dark water-soaked irregular spots near leaf margins; pale green halo; white powdery sporulation underneath leaves on damp mornings; reddish-brown rot inside tubers.",
        "causes": "Infected seed tubers, volunteer plants, and cool misty weather enabling airborne sporangia spread.",
        "management": "Destroy isolated hotspots promptly. Apply approved late-blight protectants or translaminar fungicides before prolonged wet spells per agricultural guidelines.",
        "prevention": "Always plant certified seed tubers. Hill soil well over tubers to prevent spore wash-down. Ensure generous row spacing and harvest during dry conditions.",
        "optimal_conditions": "Cool (12–20°C), fog/rain, RH > 85%.",
        "image_url": "/static/images/sample-potato-late-blight.jpg",
    },
    {
        "crop_slug": "potato",
        "class_key": "Potato___Healthy",
        "name": "Healthy Potato Leaf",
        "name_kn": "ಆರೋಗ್ಯಕರ ಆಲೂಗಡ್ಡೆ ಎಲೆ",
        "pathogen_type": "None",
        "severity": "None",
        "is_healthy": 1,
        "summary": "Clean compound potato leaves displaying uniform chlorophyll and crisp margins.",
        "symptoms": "No necrotic rings, water-soaked margins, or pale curling.",
        "causes": "Healthy soil drainage, certified tubers, and consistent field scouting.",
        "management": "Continue hilling and checking leaf undersides after cool foggy nights.",
        "prevention": "Maintain 3-year rotation and drip irrigation scheduling.",
        "optimal_conditions": "15–22°C, loose well-drained soil.",
        "image_url": "/static/images/sample-tomato-healthy.jpg",
    },
    # Maize
    {
        "crop_slug": "maize",
        "class_key": "Maize___Common_Rust",
        "name": "Common Rust",
        "name_kn": "ಮೆಕ್ಕೆಜೋಳದ ತುಕ್ಕು ರೋಗ",
        "pathogen_type": "Fungal (Puccinia sorghi)",
        "severity": "Moderate",
        "is_healthy": 0,
        "summary": "Fungal rust producing powdery cinnamon-brown pustules across upper and lower leaf surfaces.",
        "symptoms": "Small oval raised reddish-brown pustules scattered on both leaf surfaces; dust-like spores rub off on fingers; yellowing around dense clusters.",
        "causes": "Windborne Puccinia sorghi spores thriving in cool-to-mild temperatures with heavy morning dew.",
        "management": "Mild infections rarely need spraying on tolerant hybrids. If pustules spread rapidly before silking on susceptible varieties, consult extension officers regarding triazole/strobilurin sprays.",
        "prevention": "Choose rust-resistant maize hybrids, avoid overly dense planting, and time sowing to avoid peak cool-humid weather.",
        "optimal_conditions": "16–25°C, high RH, frequent dew.",
        "image_url": "/static/images/sample-maize-rust.jpg",
    },
    # Chilli
    {
        "crop_slug": "chilli",
        "class_key": "Chilli___Anthracnose",
        "name": "Chilli Anthracnose (Fruit Rot)",
        "name_kn": "ಮೆಣಸಿನಕಾಯಿ ಕಪ್ಪು ಚುಕ್ಕೆ ರೋಗ",
        "pathogen_type": "Fungal (Colletotrichum capsici)",
        "severity": "High",
        "is_healthy": 0,
        "summary": "Fungal disease causing dieback of tender shoots and sunken circular lesions on ripening chilli fruits.",
        "symptoms": "Small water-soaked sunken spots turning black/tan with concentric rings on fruits; salmon-pink spore masses in wet weather; tip dieback on young twigs.",
        "causes": "Warm humid monsoon weather, infected seed lots, splash irrigation, and dense shaded foliage.",
        "management": "Pick and destroy infected pods promptly. Apply copper oxychloride or azoxystrobin-based fungicide safely per label instructions and respect pre-harvest intervals.",
        "prevention": "Use treated certified seed, practice crop rotation, stake plants for airflow, and avoid working in wet fields.",
        "optimal_conditions": "25–30°C, RH > 80%, frequent rain.",
        "image_url": "/static/images/sample-tomato-blight.jpg",
    },
    # Coffee
    {
        "crop_slug": "coffee",
        "class_key": "Coffee___Leaf_Rust",
        "name": "Coffee Leaf Rust",
        "name_kn": "ಕಾಫಿ ಎಲೆ ತುಕ್ಕು ರೋಗ",
        "pathogen_type": "Fungal (Hemileia vastatrix)",
        "severity": "High",
        "is_healthy": 0,
        "summary": "Classic fungal rust forming powdery orange-yellow spots on the underside of coffee leaves, leading to defoliation.",
        "symptoms": "Pale yellow oil-like spots on the upper leaf surface; bright orange powdery pustules underneath; heavy premature leaf drop weakening next season's cherry yield.",
        "causes": "High monsoon humidity, inadequate shade regulation, nutrient stress, and rain-splashed spores.",
        "management": "Maintain balanced nutrition and prune heavily shaded canopy pockets. Apply Bordeaux mixture (0.5%) pre- and post-monsoon per plantation advisory.",
        "prevention": "Grow rust-tolerant arabica selections, regulate shade trees to 40–50% filtered light, and maintain clean drainage channels.",
        "optimal_conditions": "21–25°C with rain splash and dappled shade.",
        "image_url": "/static/images/sample-tomato-healthy.jpg",
    },
]

FARMING_TIPS = [
    {
        "category": "Scouting",
        "title": "Inspect the Underside of Leaves First",
        "body": "Early fungal spores, whiteflies, and rust pustules almost always appear on the shaded underside of lower leaves before upper symptoms become obvious.",
        "season": "All Seasons",
    },
    {
        "category": "Irrigation",
        "title": "Water Early in the Morning",
        "body": "Irrigating between 6 AM and 9 AM lets foliage dry rapidly in sunlight, cutting the leaf-wetness window that triggers Early and Late Blight.",
        "season": "Kharif & Rabi",
    },
    {
        "category": "Soil Health",
        "title": "Mulch to Break the Splash Cycle",
        "body": "A 5 cm layer of organic straw mulch prevents soil-borne Alternaria spores from splashing upward onto lower tomato and chilli leaves during rain.",
        "season": "Monsoon",
    },
    {
        "category": "Nutrition",
        "title": "Avoid Excess Nitrogen During Humid Spells",
        "body": "Lush, overly soft leaves created by excess urea are far more vulnerable to Rice Blast and Bacterial Leaf Blight. Split doses and balance with potassium.",
        "season": "Kharif",
    },
    {
        "category": "Photography",
        "title": "Capture Clear Diagnostic Photos",
        "body": "Hold the leaf flat in diffused daylight (avoid harsh shadows), focus cleanly on a single symptomatic leaf, and fill 60–80% of the camera frame.",
        "season": "All Seasons",
    },
]


def seed_database():
    now = utc_now_iso()
    with standalone_db() as conn:
        # 1. Seed default accounts if none exist
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            conn.execute(
                """INSERT INTO users (full_name, email, password_hash, role, location, preferred_lang, farm_size, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "Dr. Kavya Rao",
                    "admin@anna.ag",
                    generate_password_hash("AnnaAdmin@2026"),
                    "admin",
                    "Bengaluru, Karnataka",
                    "en",
                    "Research Station",
                    now,
                ),
            )
            conn.execute(
                """INSERT INTO users (full_name, email, password_hash, role, location, preferred_lang, farm_size, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "Ramesh Gowda",
                    "farmer@anna.ag",
                    generate_password_hash("AnnaFarmer@2026"),
                    "farmer",
                    "Mandya, Karnataka",
                    "kn",
                    "4.5 Acres",
                    now,
                ),
            )

        # 2. Seed crop catalog
        for crop in CROPS:
            conn.execute(
                """INSERT OR IGNORE INTO crop_catalog
                   (slug, name, name_kn, scientific_name, season, description, image_url, is_supported, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                (
                    crop["slug"],
                    crop["name"],
                    crop["name_kn"],
                    crop["scientific_name"],
                    crop["season"],
                    crop["description"],
                    crop["image_url"],
                    now,
                ),
            )

        crop_map = {
            row["slug"]: row["id"]
            for row in conn.execute("SELECT id, slug FROM crop_catalog").fetchall()
        }

        # 3. Seed diseases
        for dis in DISEASES:
            crop_id = crop_map.get(dis["crop_slug"])
            if not crop_id:
                continue
            conn.execute(
                """INSERT OR IGNORE INTO diseases
                   (crop_id, class_key, name, name_kn, pathogen_type, severity, is_healthy,
                    summary, symptoms, causes, management, prevention, optimal_conditions,
                    image_url, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    crop_id,
                    dis["class_key"],
                    dis["name"],
                    dis["name_kn"],
                    dis["pathogen_type"],
                    dis["severity"],
                    dis["is_healthy"],
                    dis["summary"],
                    dis["symptoms"],
                    dis["causes"],
                    dis["management"],
                    dis["prevention"],
                    dis["optimal_conditions"],
                    dis["image_url"],
                    now,
                    now,
                ),
            )

        # 4. Seed farming tips
        tips_count = conn.execute("SELECT COUNT(*) FROM farming_tips").fetchone()[0]
        if tips_count == 0:
            for tip in FARMING_TIPS:
                conn.execute(
                    """INSERT INTO farming_tips (category, title, body, season, is_active)
                       VALUES (?, ?, ?, ?, 1)""",
                    (tip["category"], tip["title"], tip["body"], tip["season"]),
                )

        # 5. Seed starter farmer crops, tasks, and community discussions (so new visitors see real persisted examples)
        farmer_row = conn.execute("SELECT id FROM users WHERE email = 'farmer@anna.ag'").fetchone()
        admin_row = conn.execute("SELECT id FROM users WHERE email = 'admin@anna.ag'").fetchone()

        if farmer_row:
            farmer_id = farmer_row["id"]
            if conn.execute("SELECT COUNT(*) FROM farmer_crops WHERE user_id = ?", (farmer_id,)).fetchone()[0] == 0:
                conn.execute(
                    """INSERT INTO farmer_crops
                       (user_id, crop_catalog_id, nickname, crop_type, variety, plot_name, planted_date, area_acres, health_status, notes, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        farmer_id,
                        crop_map.get("tomato"),
                        "East Ridge Tomato Block",
                        "Tomato",
                        "Arka Rakshak F1",
                        "Plot A2",
                        "2026-11-12",
                        1.5,
                        "Healthy",
                        "Drip irrigation lines checked. Mulched with dry sugarcane trash.",
                        now,
                    ),
                )
                conn.execute(
                    """INSERT INTO farmer_crops
                       (user_id, crop_catalog_id, nickname, crop_type, variety, plot_name, planted_date, area_acres, health_status, notes, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        farmer_id,
                        crop_map.get("rice"),
                        "Canal Lowland Paddy",
                        "Rice (Paddy)",
                        "Sona Masoori",
                        "Plot B1",
                        "2026-10-25",
                        3.0,
                        "Monitoring",
                        "Humidity high this week; scouting leaf tips for spindle lesions.",
                        now,
                    ),
                )

            if conn.execute("SELECT COUNT(*) FROM planner_tasks WHERE user_id = ?", (farmer_id,)).fetchone()[0] == 0:
                first_crop = conn.execute(
                    "SELECT id FROM farmer_crops WHERE user_id = ? ORDER BY id LIMIT 1", (farmer_id,)
                ).fetchone()
                second_crop = conn.execute(
                    "SELECT id FROM farmer_crops WHERE user_id = ? ORDER BY id DESC LIMIT 1", (farmer_id,)
                ).fetchone()
                tasks = [
                    (
                        farmer_id,
                        first_crop["id"] if first_crop else None,
                        "Morning lower-canopy leaf inspection",
                        "Inspection",
                        "Check bottom 3 leaf tiers on Tomato Plot A2 for dark concentric rings.",
                        "2026-12-29",
                        "High",
                        "Weekly",
                        0,
                    ),
                    (
                        farmer_id,
                        first_crop["id"] if first_crop else None,
                        "Drip irrigation cycle (6:30 AM)",
                        "Watering",
                        "Run 40-minute drip cycle; keep foliage dry.",
                        "2026-12-29",
                        "Medium",
                        "Daily",
                        0,
                    ),
                    (
                        farmer_id,
                        second_crop["id"] if second_crop else None,
                        "Balanced potash foliar nutrition review",
                        "Nutrition",
                        "Review soil moisture and split nitrogen schedule before booting stage.",
                        "2026-12-31",
                        "Medium",
                        "Once",
                        0,
                    ),
                ]
                for t in tasks:
                    conn.execute(
                        """INSERT INTO planner_tasks
                           (user_id, farmer_crop_id, title, category, description, due_date, priority, recurrence, is_completed, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (*t, now),
                    )

            if conn.execute("SELECT COUNT(*) FROM diary_entries WHERE user_id = ?", (farmer_id,)).fetchone()[0] == 0:
                first_crop = conn.execute(
                    "SELECT id FROM farmer_crops WHERE user_id = ? ORDER BY id LIMIT 1", (farmer_id,)
                ).fetchone()
                if first_crop:
                    conn.execute(
                        """INSERT INTO diary_entries
                           (user_id, farmer_crop_id, title, observation, stage, condition_tag, image_path, observed_at, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            farmer_id,
                            first_crop["id"],
                            "Baseline healthy canopy check",
                            "Leaves are vibrant green with even morning dew and strong flowering clusters across row 1 to 6.",
                            "Flowering",
                            "Healthy",
                            "/static/images/leaf-healthy.png",
                            "2026-12-20",
                            now,
                        ),
                    )
                    conn.execute(
                        """INSERT INTO diary_entries
                           (user_id, farmer_crop_id, title, observation, stage, condition_tag, image_path, observed_at, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            farmer_id,
                            first_crop["id"],
                            "Post-rain lower leaf watch",
                            "Observed two isolated brown concentric spots on an older bottom leaf near the border row. Pruned affected leaf for airflow.",
                            "Fruiting",
                            "Watch",
                            "/static/images/disease-tomato-blight.png",
                            "2026-12-26",
                            now,
                        ),
                    )

        if conn.execute("SELECT COUNT(*) FROM community_posts").fetchone()[0] == 0 and farmer_row and admin_row:
            p1 = conn.execute(
                """INSERT INTO community_posts
                   (user_id, title, body, crop_tag, post_type, image_path, likes_count, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'Published', ?)""",
                (
                    farmer_row["id"],
                    "Early morning spindle spots on Sona Masoori paddy — best next step?",
                    "Noticed two small gray-centered diamond spots along the humid canal edge of Plot B1. Humidity has stayed above 85% since Tuesday. Should I hold back the planned urea top-dressing?",
                    "Rice (Paddy)",
                    "Question",
                    "/static/images/disease-rice-blast.png",
                    4,
                    now,
                ),
            ).lastrowid
            conn.execute(
                """INSERT INTO community_replies (post_id, user_id, body, created_at)
                   VALUES (?, ?, ?, ?)""",
                (
                    p1,
                    admin_row["id"],
                    "Yes — pausing extra nitrogen right away is smart when diamond blast-like lesions appear. Inspect 20 random hills along the shaded edge and contact your local KVK/extension desk if lesions expand beyond the lower leaves.",
                    now,
                ),
            )
            conn.execute(
                """INSERT INTO community_posts
                   (user_id, title, body, crop_tag, post_type, image_path, likes_count, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'Published', ?)""",
                (
                    admin_row["id"],
                    "Tip: Straw mulching cut lower-leaf splash on our trial tomato plot",
                    "Over two humid weeks, keeping a clean 5 cm mulch barrier plus bottom-leaf pruning noticeably reduced soil splash on lower tomato tiers compared with bare beds.",
                    "Tomato",
                    "Tip",
                    "/static/images/leaf-healthy.png",
                    7,
                    now,
                ),
            )

        if conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0 and farmer_row:
            conn.execute(
                """INSERT INTO feedback (user_id, name, email, category, rating, message, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'Reviewed', ?)""",
                (
                    farmer_row["id"],
                    "Ramesh Gowda",
                    "farmer@anna.ag",
                    "Assistant",
                    5,
                    "Kannada voice suggestions in Ask ANNA make morning field checks much faster.",
                    now,
                ),
            )
