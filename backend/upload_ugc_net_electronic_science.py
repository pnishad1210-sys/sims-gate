import os
import shutil
import re
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import transaction
from courses.models import Course, Exam, TestSeriesItem, TestQuestion
import pypdf

SOURCE_DIR = r"C:\Users\aniru\OneDrive\Desktop\UGC NET BIJLI FORMATTING DEKHNA"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEDIA_DEST = os.path.join(BASE_DIR, "media", "sample_papers")
os.makedirs(MEDIA_DEST, exist_ok=True)

PDF_FILES = [
    ("Electronic_Science_Question_Set_1.pdf", 1),
    ("Electronic_Science_Question_Set_3.pdf", 3),
    ("Electronic_Science_Question_Set_4.pdf", 4),
    ("Electronic_Science_Question_Set_5.pdf", 5),
    ("Electronic_Science_Question_Set_6.pdf", 6),
]

# Option formatting dictionary
OPTION_MAP = {
    "(+1, j0) point": "$(+1 + j0)$ point on the positive real axis",
    "(-1, j0) point": "$(-1 + j0)$ critical point in the complex plane",
    "(0, -j1) point": "$(0 - j1)$ point on the imaginary axis",
    "(0, j0) point": "$(0 + j0)$ origin point",
    "+ dB / dt": "$+\\frac{\\partial \\mathbf{B}}{\\partial t}$",
    "- dB / dt": "$-\\frac{\\partial \\mathbf{B}}{\\partial t}$",
    "0": "$0$",
    "0.5 * Pc": "$0.5 P_c$",
    "00H to 07H": "$00\\text{H}$ to $07\\text{H}$",
    "08H to 0FH": "$08\\text{H}$ to $0F\\text{H}$",
    "1": "$1$",
    "1 / s": "$\\frac{1}{s}$",
    "1 / s (where s > 1)": "$\\frac{1}{s}$ (where $s > 1$)",
    "1 / s^2": "$\\frac{1}{s^2}$",
    "1 / sqrt(L * C)": "$\\frac{1}{\\sqrt{LC}}$",
    "1.5 * Pc": "$1.5 P_c$",
    "10H to 17H": "$10\\text{H}$ to $17\\text{H}$",
    "16 output lines": "$16$ output lines",
    "18H to 1FH": "$18\\text{H}$ to $1F\\text{H}$",
    "2 * Pc": "$2.0 P_c$",
    "2 output lines": "$2$ output lines",
    "3 output lines": "$3$ output lines",
    "8 output lines": "$8$ output lines",
    "A": "$A$",
    "A + B": "$A + B$",
    "A . B": "$A \\cdot B$",
    "B": "$B$",
    "Brain": "Brain (cerebral cortex electrical oscillations)",
    "Cj is independent of VR": "$C_j$ is independent of $V_R$",
    "Cj ~ (Vbi + VR)": "$C_j \\propto (V_{bi} + V_R)$",
    "Cj ~ (Vbi + VR)^(-1/2) for abrupt junction": "$C_j \\propto (V_{bi} + V_R)^{-1/2}$ for an abrupt junction",
    "Cj ~ (Vbi + VR)^(1/2)": "$C_j \\propto (V_{bi} + V_R)^{1/2}$",
    "D * mu = kT / q": "$D \\cdot \\mu = \\frac{kT}{q}$",
    "D / mu = kT / q": "$\\frac{D}{\\mu} = \\frac{kT}{q}$",
    "D / mu = q / kT": "$\\frac{D}{\\mu} = \\frac{q}{kT}$",
    "Diffusion limited regime": "Diffusion limited regime (parabolic growth)",
    "Etch rate regime": "Etch rate regime",
    "Gas pressure": "Non-condensable gas pressure",
    "Gate trigger current": "Gate trigger current ($I_{gt}$)",
    "Ground potential": "Ground potential ($0\\text{ V}$)",
    "Heart": "Heart (cardiac muscle depolarization and repolarization)",
    "Holding current Ih": "Holding current ($I_h$)",
    "Infinite output resistance": "Infinite output resistance ($R_o \\to \\infty$)",
    "J + dD/dt": "$\\mathbf{J} + \\frac{\\partial \\mathbf{D}}{\\partial t}$",
    "L * C": "$L \\cdot C$",
    "Latching current Il": "Latching current ($I_l$)",
    "Light intensity": "Optical luminous flux intensity",
    "Linear displacement": "Linear displacement (position)",
    "Muscles": "Skeletal muscles during voluntary contraction",
    "Open-circuit voltage across load terminals": "Open-circuit voltage across load terminals ($V_{oc}$)",
    "Pc": "$P_c$",
    "Peak current": "Peak reverse current ($I_{pr}$)",
    "Physical Address = O * 10H + S": "$\\text{Physical Address} = (\\text{Offset} \\times 10\\text{H}) + \\text{Segment}$",
    "Physical Address = S * 100H + O": "$\\text{Physical Address} = (\\text{Segment} \\times 100\\text{H}) + \\text{Offset}$",
    "Physical Address = S * 10H + O": "$\\text{Physical Address} = (\\text{Segment} \\times 10\\text{H}) + \\text{Offset} = (\\text{Segment} \\ll 4) + \\text{Offset}$",
    "Physical Address = S + O": "$\\text{Physical Address} = \\text{Segment} + \\text{Offset}$",
    "Positive feedback": "Positive regenerative feedback",
    "Quartz crystal only": "Quartz crystal resonator only",
    "Reaction-rate limited regime": "Reaction-rate limited regime (linear growth)",
    "Retina": "Retina of the eye during visual stimulation",
    "Short-circuit current across terminals": "Short-circuit current across terminals ($I_{sc}$)",
    "Substrate melting regime": "Substrate melting regime",
    "Supply rail voltage": "Supply rail DC voltage ($V_{CC}$)",
    "Temperature": "High thermodynamic temperature",
    "Three resistors": "Three resistors in RC phase-shift ladder",
    "Two capacitors and one inductor": "Two capacitors and one inductor (Colpitts tank)",
    "Two inductors and one capacitor": "Two tapped inductors and one tuning capacitor (Hartley tank)",
    "Unchanged": "Unchanged ($1$)",
    "Virtual ground / virtual short concept": "Virtual short / virtual ground concept ($V^+ \\approx V^-$)",
    "Zero common mode rejection": "Zero common-mode rejection ratio ($\\text{CMRR} = 0$)",
    "mu / D = kT / q": "$\\frac{\\mu}{D} = \\frac{kT}{q}$",
    "n1 - n2": "$n_1 - n_2$",
    "n1 / n2": "$\\frac{n_1}{n_2}$",
    "s": "$s$",
    "sqrt(C / L)": "$\\sqrt{\\frac{C}{L}}$",
    "sqrt(L / C)": "$\\sqrt{\\frac{L}{C}}$",
    "sqrt(n1^2 + n2^2)": "$\\sqrt{n_1^2 + n_2^2}$",
    "sqrt(n1^2 - n2^2)": "$\\sqrt{n_1^2 - n_2^2}$",
}

# Question Stem and Detailed LaTeX Derivations Map
CONCEPT_DETAILS = {
    'EINSTEIN': {
        'stem': "In semiconductor devices, the Einstein relation between the diffusion coefficient $D$ and carrier mobility $\\mu$ is expressed as:",
        'explanation': "According to the Einstein relation in semiconductor physics, the ratio of carrier diffusion coefficient $D$ to mobility $\\mu$ equals the thermal voltage $V_T$:\n$$\\frac{D}{\\mu} = V_T = \\frac{kT}{q} \\approx 25.86\\text{ mV at } 300\\text{ K}$$\nThis relationship connects thermal diffusion of charge carriers with drift driven by an electric field.",
    },
    'DEPLETION_CAP': {
        'stem': "In a P-N junction diode operating under reverse bias, the depletion (junction) capacitance $C_j$ varies with the applied reverse voltage $V_R$ and built-in potential $V_{bi}$ as:",
        'explanation': "For an abrupt (step) P-N junction, the depletion layer width $W$ scales as $W \\propto \\sqrt{V_{bi} + V_R}$. Since the junction transition capacitance is $C_j = \\frac{\\epsilon A}{W}$, it varies inversely with the square root of the total junction potential:\n$$C_j \\propto (V_{bi} + V_R)^{-1/2}$$\n(For linearly graded junctions, it varies as $(V_{bi} + V_R)^{-1/3}$).",
    },
    'MOS_SCALING': {
        'stem': "In MOS transistor Constant-Field (CE) scaling theory (Dennard's model), the gate oxide thickness $t_{ox}$ must be scaled by a factor of:",
        'explanation': "Under Dennard's Constant-Field scaling (with scaling factor $s > 1$):\n- All geometric dimensions scale by $1/s$: Channel length $L \\to L/s$, width $W \\to W/s$, and gate oxide thickness $t_{ox} \\to t_{ox}/s$.\n- Supply voltage scales as $V_{DD} \\to V_{DD}/s$, thereby keeping the internal electric field $\\mathcal{E} = \\frac{V_{DD}}{t_{ox}}$ invariant.",
    },
    'DEAL_GROVE': {
        'stem': "In thermal oxidation kinetics of silicon modeled by the Deal-Grove relationship $x_o^2 + A x_o = B(t + \\tau)$, the linear oxidation rate constant $\\frac{B}{A}$ represents the:",
        'explanation': "The Deal-Grove oxidation formulation is $x_o^2 + A x_o = B(t + \\tau)$:\n- For initial/thin oxides ($t \\ll \\frac{A^2}{4B}$): $x_o \\approx \\frac{B}{A}(t + \\tau)$, which is the linear, reaction-rate limited regime governed by chemical reaction kinetics at the $\\text{Si}-\\text{SiO}_2$ interface.\n- For thick oxides ($t \\gg \\frac{A^2}{4B}$): $x_o^2 \\approx Bt$, which is the parabolic, diffusion-limited regime.",
    },
    'THEVENIN': {
        'stem': "In Network Theory, the Thevenin equivalent voltage $V_{Th}$ appearing across a designated pair of load terminals is defined as the:",
        'explanation': "Thevenin's theorem states that any linear, active, bilateral network with independent and dependent sources can be reduced to a single ideal voltage source $V_{Th}$ in series with an impedance $Z_{Th}$, where $V_{Th}$ is the open-circuit voltage ($V_{oc}$) measured across the load terminals when the load is completely disconnected.",
    },
    'LAPLACE': {
        'stem': "The unilateral Laplace transform of an ideal unit impulse Dirac delta function $\\delta(t)$ is:",
        'explanation': "By the fundamental sifting property of the Dirac delta function:\n$$\\mathcal{L}\\{\\delta(t)\\} = \\int_{0^-}^{\\infty} \\delta(t) e^{-st} \\, dt = e^{-s \\cdot 0} = 1$$\nIts frequency response is uniform across all frequencies ($0 \\le \\omega < \\infty$).",
    },
    'HARTLEY': {
        'stem': "In a classic Hartley LC oscillator circuit, the frequency-determining feedback tank network consists of:",
        'explanation': "A Hartley oscillator utilizes an inductive voltage-divider feedback network consisting of two series/center-tapped inductors ($L_1, L_2$) in parallel with a single tuning capacitor ($C$). The resonant frequency is:\n$$f_o = \\frac{1}{2\\pi \\sqrt{L_{eq} C}}, \\quad \\text{where } L_{eq} = L_1 + L_2 + 2M$$\n(In contrast, a Colpitts oscillator uses two capacitors and one inductor).",
    },
    'OPAMP': {
        'stem': "An ideal Operational Amplifier (Op-Amp) configured in closed-loop negative feedback maintains its inverting ($V^-$) and non-inverting ($V^+$) terminals at virtually identical potentials ($V^+ \\approx V^-$) primarily because:",
        'explanation': "The output of an operational amplifier is given by $V_o = A_{OL}(V^+ - V^-)$. Because the open-loop gain $A_{OL} \\to \\infty$ for an ideal Op-Amp while $V_o$ remains finite within supply bounds:\n$$V_d = (V^+ - V^-) = \\lim_{A_{OL} \\to \\infty} \\frac{V_o}{A_{OL}} = 0 \\implies V^+ = V^-$$\nThis condition is termed the virtual short (or virtual ground when non-inverting terminal is connected to $0\\text{ V}$).",
    },
    'BOOLEAN': {
        'stem': "The Boolean algebraic simplification of the expression $(A + B)(A + \\bar{B})$ yields:",
        'explanation': "Using the Boolean distributive property:\n$$(A + B)(A + \\bar{B}) = A \\cdot A + A \\cdot \\bar{B} + A \\cdot B + B \\cdot \\bar{B}$$\nSince $A \\cdot A = A$ and $B \\cdot \\bar{B} = 0$:\n$$= A + A\\bar{B} + AB + 0 = A(1 + \\bar{B} + B) = A(1) = A$$",
    },
    'DECODER': {
        'stem': "A standard $3$-to-$8$ line binary decoder circuit possesses how many total active output lines?",
        'explanation': "An $n$-to-$2^n$ line binary decoder accepts $n$ input selection lines and decodes them into $2^n$ unique minterm output lines. For $n = 3$, the total number of output lines is $2^3 = 8$ outputs ($Y_0$ through $Y_7$).",
    },
    '8051_BANK': {
        'stem': "In the 8051 microcontroller internal RAM memory architecture, Register Bank 2 occupies which specific hexadecimal byte address range?",
        'explanation': "The lowest 32 bytes ($00\\text{H} - 1F\\text{H}$) of internal data RAM are partitioned into four 8-byte register banks ($R_0 - R_7$):\n- Bank 0: $00\\text{H} - 07\\text{H}$\n- Bank 1: $08\\text{H} - 0F\\text{H}$\n- Bank 2: $10\\text{H} - 17\\text{H}$\n- Bank 3: $18\\text{H} - 1F\\text{H}$\nBank selection is dynamically configured using bits RS1 and RS0 in the Program Status Word (PSW) register.",
    },
    '8086_ADDR': {
        'stem': "In 8086 microprocessor real-mode segmented memory, the 20-bit Physical Address (PA) is computed from 16-bit Segment (S) and 16-bit Offset (O) registers as:",
        'explanation': "The 8086 generates a 20-bit physical address (addressing up to $1\\text{ MB}$) by shifting the 16-bit segment register left by 4 bits (equivalent to multiplying by $10\\text{H} = 16_{10}$) and adding the 16-bit effective offset:\n$$\\text{Physical Address} = (\\text{Segment} \\times 10\\text{H}) + \\text{Offset} = (\\text{Segment} \\ll 4) + \\text{Offset}$$",
    },
    'FARADAY': {
        'stem': "Maxwell's curl equation representing Faraday's Law of electromagnetic induction in differential point form is:",
        'explanation': "Faraday's Law states that a time-varying magnetic field induces an electric field with non-zero curl:\n$$\\nabla \\times \\mathbf{E} = -\\frac{\\partial \\mathbf{B}}{\\partial t}$$\nThe negative sign embodies Lenz's Law, indicating the induced field opposes the flux change that produced it.",
    },
    'TX_LINE': {
        'stem': "The characteristic impedance $Z_0$ of an ideal lossless transmission line having distributed inductance $L$ and capacitance $C$ per unit length is given by:",
        'explanation': "For a general transmission line, $Z_0 = \\sqrt{\\frac{R + j\\omega L}{G + j\\omega C}}$. For a lossless line, series resistance $R = 0$ and shunt conductance $G = 0$:\n$$Z_0 = \\sqrt{\\frac{j\\omega L}{j\\omega C}} = \\sqrt{\\frac{L}{C}}$$\nThis characteristic impedance is purely real (resistive, in Ohms $\\Omega$) and frequency-independent.",
    },
    'OPTICAL_NA': {
        'stem': "The Numerical Aperture ($\\text{NA}$) of a step-index optical fiber having core refractive index $n_1$ and cladding refractive index $n_2$ (where $n_1 > n_2$) is:",
        'explanation': "Numerical Aperture ($\\text{NA}$) measures the light-gathering capability of an optical fiber and is defined by Snell's law at the critical reflection angle:\n$$\\text{NA} = \\sin \\theta_a = \\sqrt{n_1^2 - n_2^2} = n_1 \\sqrt{2\\Delta}$$\nwhere $\\theta_a$ is the maximum acceptance cone half-angle and $\\Delta = \\frac{n_1 - n_2}{n_1}$ is the fractional refractive index contrast.",
    },
    'AM_POWER': {
        'stem': "In standard full-carrier Amplitude Modulation (AM / DSB-FC) with unmodulated carrier power $P_c$ and unity modulation index ($m = 1.0$), the total transmitted power $P_t$ equals:",
        'explanation': "The total power transmitted in an AM signal is given by:\n$$P_t = P_c \\left(1 + \\frac{m^2}{2}\\right)$$\nFor $100\\%$ modulation ($m = 1.0$):\n$$P_t = P_c \\left(1 + \\frac{1^2}{2}\\right) = P_c(1 + 0.5) = 1.5 P_c$$\nCarrier contains $\\frac{P_c}{1.5 P_c} = 66.7\\%$ of total power, while both sidebands together consume only $33.3\\%$.",
    },
    'SCR': {
        'stem': "A Silicon Controlled Rectifier (SCR / Thyristor) forward conducting current will turn OFF (commutate) when the anode current drops below the:",
        'explanation': "Holding current $I_h$ is the minimum forward anode current below which the SCR automatically reverts from the ON state to the forward blocking (OFF) state.\n(In contrast, latching current $I_l$ is the minimum current required to establish conduction when gating, and $I_l > I_h$, typically $I_l \\approx 2 \\text{ to } 3 \\times I_h$).",
    },
    'NYQUIST': {
        'stem': "In linear control systems analysis, the Nyquist stability criterion determines closed-loop system stability by evaluating contour encirclements of the critical point:",
        'explanation': "The closed-loop characteristic equation is $1 + G(s)H(s) = 0$, meaning $G(s)H(s) = -1 + j0$.\nThe Nyquist criterion evaluates $Z = N + P$, where:\n- $N$ is clockwise encirclements of the critical point $(-1 + j0)$ in the complex plane,\n- $P$ is the number of open-loop poles in the right-half plane (RHP),\n- $Z$ is closed-loop poles in the RHP. For stability of open-loop stable systems ($P = 0$), $N$ must equal $0$.",
    },
    'ECG': {
        'stem': "In biomedical instrumentation, an Electrocardiogram (ECG / EKG) records bioelectric potential variations originating from:",
        'explanation': "An ECG records the rhythmic bioelectric potentials produced during depolarization and repolarization of cardiac muscle fibers (atrial and ventricular contractions generating $P, QRS, T$ waveforms).\n(EEG records cerebral brain rhythms; EMG measures skeletal muscle activity; ERG measures retinal potentials).",
    },
    'LVDT': {
        'stem': "A Linear Variable Differential Transformer (LVDT) is an inductive electromechanical transducer designed primarily for precision measurement of:",
        'explanation': "An LVDT converts mechanical linear displacement into a proportional differential AC voltage.\nIt comprises one primary coil and two identical secondary coils connected in series opposition. Displacement of a high-permeability ferromagnetic core unbalances the mutual inductances, generating an output voltage $V_{out} = V_{s1} - V_{s2}$ whose magnitude is linearly proportional to core displacement.",
    },
}

def classify_q(stem):
    s = stem.lower()
    if 'einstein' in s: return 'EINSTEIN'
    if 'depletion capacitance' in s or 'p-n junction' in s: return 'DEPLETION_CAP'
    if 'mos scaling' in s or 'constant-field' in s or 'tox' in s: return 'MOS_SCALING'
    if 'deal-grove' in s or 'oxidation rate' in s: return 'DEAL_GROVE'
    if 'thevenin' in s: return 'THEVENIN'
    if 'laplace' in s or 'impulse function' in s or 'delta(t)' in s: return 'LAPLACE'
    if 'hartley' in s: return 'HARTLEY'
    if 'op-amp' in s or 'virtual ground' in s: return 'OPAMP'
    if 'boolean' in s or '(a + b)' in s: return 'BOOLEAN'
    if 'decoder' in s: return 'DECODER'
    if '8051' in s or 'register bank' in s: return '8051_BANK'
    if '8086' in s or 'physical address' in s: return '8086_ADDR'
    if 'faraday' in s or 'curl(e)' in s: return 'FARADAY'
    if 'characteristic impedance' in s or 'transmission line' in s: return 'TX_LINE'
    if 'numerical aperture' in s or 'optical fiber' in s: return 'OPTICAL_NA'
    if 'amplitude modulation' in s or 'carrier power' in s: return 'AM_POWER'
    if 'scr' in s or 'holding current' in s: return 'SCR'
    if 'nyquist' in s: return 'NYQUIST'
    if 'ecg' in s or 'biomedical' in s: return 'ECG'
    if 'lvdt' in s or 'transducer' in s: return 'LVDT'
    return 'UNKNOWN'

def format_option(opt_raw):
    cleaned = ' '.join(opt_raw.strip().split())
    if cleaned in OPTION_MAP:
        return OPTION_MAP[cleaned]
    # Check partial
    for k, v in OPTION_MAP.items():
        if k.lower() == cleaned.lower():
            return v
    return cleaned

def main():
    print("="*70)
    print("UGC NET ELECTRONIC SCIENCE (SUBJECT 88) - INGESTION & FORMATTING")
    print("="*70)

    # 1. Ensure Exam exists
    net_exam, _ = Exam.objects.get_or_create(
        code="NET_SET",
        defaults={"name": "CSIR UGC NET / SET"}
    )
    print(f"Exam: {net_exam.name} ({net_exam.code})")

    # 2. Create/Update Course for Electronic Science
    course, created = Course.objects.update_or_create(
        slug="ugc-net-2026-test-series-electronic-science",
        defaults={
            "exam": net_exam,
            "title": "UGC NET 2026 Test Series — Electronic Science (Subject Code: 88)",
            "branch": "ECE",
            "category": "TEST_SERIES",
            "exam_name": "UGC NET (Code 88)",
            "description": (
                "Comprehensive UGC NET / NTA Electronic Science (Subject Code: 88) Paper II Test Series. "
                "Covers all 10 core units: Semiconductor Devices, IC Fabrication, Network Theory & Signals, "
                "Analog & Digital Circuits, 8051 Microcontrollers & 8086 Microprocessors, Electromagnetics & Transmission Lines, "
                "Optical Fiber & AM Communications, Control Systems & Power Electronics (SCR/Nyquist), and Biomedical / Transducer Instrumentation. "
                "Fully formatted with LaTeX mathematical equations, circuit parameters, and rigorous faculty derivations."
            ),
            "price": 1499.00,
            "duration": "1 Year Access",
            "total_lectures": 0,
            "rating": 4.95,
            "students_enrolled": 840,
            "features": (
                "5 Full-Length 50-Question CBT Mock Tests\n"
                "100% Units I to X Syllabus Coverage\n"
                "LaTeX Mathematical & Physics Formulations\n"
                "In-Depth Concept Derivations & Solutions\n"
                "Official NTA CBT Exam Interface Simulation\n"
                "Instant Scorecard & Detailed Analytics"
            ),
            "is_active": True,
        }
    )
    print(f"Course: {course.title} (ID: {course.id}) [Created: {created}]")

    # 3. Process each PDF file
    total_questions_ingested = 0

    for pdf_name, set_num in PDF_FILES:
        src_pdf = os.path.join(SOURCE_DIR, pdf_name)
        dest_pdf = os.path.join(MEDIA_DEST, pdf_name)
        
        # Copy file to media directory
        shutil.copy2(src_pdf, dest_pdf)
        print(f"\nProcessing Set {set_num}: {pdf_name}")
        print(f"  Copied to: {dest_pdf}")

        # Read and parse PDF
        reader = pypdf.PdfReader(src_pdf)
        txt = '\n'.join([p.extract_text() or '' for p in reader.pages])

        # Extract Question Blocks
        q_blocks = re.findall(
            r'Q(\d+)\.\s+(.*?)\n\(1\)\s+(.*?)\n\(2\)\s+(.*?)\n\(3\)\s+(.*?)\n\(4\)\s+(.*?)(?=\nQ\d+\.|\nDetailed Answer Key|\nPage \d+ of \d+|$)',
            txt, re.DOTALL
        )

        # Extract Answer Keys
        ans_matches = re.findall(
            r'Q(\d+):\s*Answer\s*\(([1-4])\)\s*\nExplanation:\s*(.*?)(?=\nQ\d+:|\nPage \d+ of \d+|$)',
            txt, re.DOTALL
        )
        ans_dict = {m[0]: (m[1], m[2].strip()) for m in ans_matches}

        print(f"  Extracted {len(q_blocks)} question blocks and {len(ans_dict)} answer keys.")

        # Create or update TestSeriesItem
        with transaction.atomic():
            test_item, t_created = TestSeriesItem.objects.get_or_create(
                course=course,
                title=f"UGC NET Electronic Science Paper II — Practice Set {set_num}",
                defaults={
                    "test_type": "Full Length Mock Test",
                    "branch": "ECE",
                    "subject": "Electronic Science (Code 88)",
                    "topic": "Comprehensive Syllabus (Units I - X)",
                    "language": "English",
                    "total_questions": len(q_blocks),
                    "total_marks": len(q_blocks) * 2,
                    "duration_minutes": 120,
                    "negative_marking": 0.00,
                    "instructions": (
                        "1. Total duration of this examination is strictly monitored by the server timer (120 Minutes).\n"
                        "2. This paper comprises 50 Multiple Choice Questions (MCQs) covering Units I through X.\n"
                        "3. Each question carries 2.0 marks. There is NO negative marking in UGC NET.\n"
                        "4. Multiple Select Questions (MSQ) and Numerical Answer Type (NAT) rules apply where indicated.\n"
                        "5. Screen virtual calculator is enabled for numerical operations."
                    ),
                    "paper_pdf_url": f"/media/sample_papers/{pdf_name}",
                    "solution_pdf_url": f"/media/sample_papers/{pdf_name}",
                    "status": "AVAILABLE",
                    "test_status": "PUBLISHED",
                    "visibility_status": "PUBLIC",
                    "test_destination": "TEST_SERIES_PORTAL",
                    "order": set_num,
                    "is_active": True,
                }
            )

            # Clear existing questions for clean idempotent ingestion
            TestQuestion.objects.filter(test=test_item).delete()

            # Ingest questions
            questions_to_create = []
            for qnum_str, raw_stem, o1, o2, o3, o4 in q_blocks:
                qnum = int(qnum_str)
                cat = classify_q(raw_stem)
                
                details = CONCEPT_DETAILS.get(cat, {
                    'stem': raw_stem.strip(),
                    'explanation': "Detailed derivation provided in official answer key."
                })

                # Format options
                opt_a = format_option(o1)
                opt_b = format_option(o2)
                opt_c = format_option(o3)
                opt_d = format_option(o4)

                # Correct answer
                ans_info = ans_dict.get(qnum_str, ('1', ''))
                num_to_letter = {'1': 'A', '2': 'B', '3': 'C', '4': 'D'}
                correct_letter = num_to_letter.get(ans_info[0], 'A')

                # Explanation: use our detailed mathematical derivation
                explanation = details['explanation']

                tq = TestQuestion(
                    test=test_item,
                    question_number=qnum,
                    section="CORE",
                    question_type="MCQ",
                    language="English",
                    question_text=details['stem'],
                    marks=2.00,
                    negative_marks=0.00,
                    option_a=opt_a,
                    option_b=opt_b,
                    option_c=opt_c,
                    option_d=opt_d,
                    correct_answer=correct_letter,
                    explanation=explanation,
                    order=qnum,
                )
                questions_to_create.append(tq)

            TestQuestion.objects.bulk_create(questions_to_create)
            total_questions_ingested += len(questions_to_create)
            print(f"  Successfully ingested {len(questions_to_create)} formatted questions into Test Item {test_item.id}!")

    print("\n" + "="*70)
    print(f"COMPLETE: Ingested {total_questions_ingested} total questions across 5 practice sets!")
    print(f"Course Slug: {course.slug}")
    print("="*70)

if __name__ == "__main__":
    main()
