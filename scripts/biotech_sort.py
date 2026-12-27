# -*- coding: utf-8 -*-
"""Which disease and which kind of drug a ClinicalTrials.gov record is about. Used by update_biotech.py.

Each trial gets one disease and one kind (the first rule that matches), so the cells of the map add up.
Names of drug candidates that do not say what they are (SHR-A1811) are listed by hand below; add new ones there.
"""
import re

# key, Chinese, English
KINDS = [("small", "小分子、多肽及未注明", "Small molecules & not stated"), ("mab", "单抗", "Antibodies"), ("bi", "双抗/多抗", "Bispecifics"), ("adc", "ADC", "ADCs"), ("glp", "GLP-1 类", "GLP-1 class"), ("cell", "细胞治疗", "Cell therapy"),
         ("gene", "基因治疗和编辑", "Gene therapy & editing"), ("rna", "小核酸", "RNA drugs (siRNA, ASO)"), ("vac", "疫苗", "Vaccines"), ("radio", "核药和显像剂", "Radiopharmaceuticals"), ("deg", "蛋白降解", "Protein degraders")]
AREAS = [("solid", "实体肿瘤", "Solid tumours"), ("blood", "血液肿瘤", "Blood cancers"), ("meta", "肥胖和糖尿病", "Obesity & diabetes"), ("cardio", "心血管和肾病", "Heart & kidney"), ("immune", "自身免疫", "Autoimmune"), ("neuro", "神经", "Neurology"),
         ("psych", "精神和成瘾", "Psychiatry"), ("infect", "感染", "Infections"), ("resp", "呼吸", "Respiratory"), ("liver", "消化和肝病", "Gut & liver"), ("eye", "眼科", "Eye"), ("rare", "罕见遗传病", "Rare genetic"), ("pain", "疼痛和麻醉", "Pain & anaesthesia"), ("other", "其他和健康人", "Other & healthy volunteers")]

ADC = (r"SHR-?A\d{4}|BL-?B01D1|BL-?M0?7D1|BL-?M\d{2}D1|SKB264|MK-?2870|SKB315|SKB410|HS-?20089|HS-?20093|HS-?20105|HS-?20122|JSKN0\d\d|TQB2102|TQB2930A|RC48|RC118|RC88|RC108|DB-?13\d\d|BNT32[345]|9MW2821|9MW2921|MRG00\d|FDA018|FDA022|IBI343|IBI354|IBI3001|IBI3009|IBI3014|"
       r"LM-?30[0-9]|CMG901|AZD0901|AZD5335|AZD8205|AZD9592|YL20\d|YL21\d|YL242|SYS6010|SYSA1801|DP303c|HLX43|HLX42|CUSP06|BAT8\d{3}|DS-?8201|DS-?1062|U3-?1402|DS-?7300|DS-?6000|DS-?3939|MK-?2400|MK-?5909|MK-?1022|MK-?1026ADC|ABBV-?400|ABBV-?706|ABBV-?383ADC|Temab-?A|GSK5?764227|GSK5733584|PF-08046\d+|SGN-?\w+|ZL-1310|ESG401|FZ-AD\d+|TORL|EMB-?\w*ADC|GQ1001|XNW27011|MHB\w+|SIBP-A\d+|LY4052031|LY4101174|LY4170156|TUB-?0\d\d|BHV-1510|Dato-?DXd|T-?DXd|HER3-?DXd|I-?DXd|R-?DXd|sac-?TMT|iza-?bren|\bT-?DM1\b")
BI = (r"AK1(04|12|29|30|31|46|50)|BNT327|PM8002|SSGJ-?707|PF-?08634404|MK-?2010|LM-?299|RC148|HLX37|SHR-?(1701|7367|A2102B)|IBI(363|318|389|343B|3003|3020)|KN0(26|46)|ZG00[56]|ZG006|QL1706|SI-?B00[13]|SCTB14|CS2009|JS207|JS212B|TQB2\d{3}B|LBL-0\d\d|EMB-?0[126]|GEN10\d\d|AMG ?(757|509|451|420)|"
      r"REGN(5458|5459|1979|4018|5668|5678|7075)|MCLA-?1\d\d|ABBV-?383|JNJ-?(6400|6440|6418|6372|7802|7922|8178|7957)\w*|RO7082859|RO7121661|BI ?764532|MK-?6070|HPN328|XmAb\d+|CM(310B|336|313B|355|350)|GR1803|F182112|INBRX-?106|zanidatamab|faricimab|emicizumab|amivantamab|tamab\b(?<!trastuzumab)")
RAW = [
    ("cell", r"CAR-?\s?(T|NK|M)\b|\bCAR-\w+ T|chimeric antigen|\bTCR-?T\b|\bTILs?\b|tumou?r[- ]infiltrating|cel\b(?<!temcel)|cells? inject|natural killer cell|\bNK cell|stem cell|stromal cell|mesenchymal|cell therapy|T[- ]cells? (infusion|therapy|product|injection)|autologous .{0,30}cells?|allogeneic .{0,30}cells?|dendritic cell|\biPSC|islet cell|\bMSCs?\b|lymphocyte infusion|\bCIK\b|regulatory T cells?|\bTregs?\b infusion"),
    ("gene", r"(parvovec|vec)\b(?<!laherparepvec)|gene therapy|\br?AAV\d|\bAAV[- ](mediated|based|vector|gene|h)|adeno-?associated|CRISPR|gene[- ]edit|base[- ]edit|prime edit|lentivir|ex vivo gene|gene \w+vec\b|temcel\b|NTLA-\d+|VERVE-?\d+|BEAM-?\d+|oncolytic|HSV-?1? |adenovir\w* p53"),
    ("radio", r"177[- ]?Lu|Lu[- ]?177|lutetium|225[- ]?Ac|Ac[- ]?225|actinium|212[- ]?Pb|Pb[- ]?212|radioligand|radiopharm|131[- ]?I\b|I[- ]?131\b|iodine[- ]131|radium|Ra[- ]?223|90[- ]?Y\b|yttrium|161[- ]?Tb|astatine|211[- ]?At|68[- ]?Ga|Ga[- ]?68|18[- ]?F\b|F[- ]?18\b|\[18F\]|99m|64[- ]?Cu|89[- ]?Zr|PSMA PET"),
    ("rna", r"siran\b|\bsiRNA|\bRNAi\b|small interfering|rsen\b|mRNA-3\d{3}|antisense|oligonucleotide|\bASO\b|aptamer|microRNA|\bmiR-|exon[- ]skipping|rostudirsen|\bAOC\b"),
    ("vac", r"vaccin|\bmRNA-?\d+|toxoid|V940|intismeran|autogene cevumeran|immuniz|neoantigen|V116|V181|PCV\d+|\bRSVpreF"),
    ("adc", r"(deruxtecan|vedotin|govitecan|tirumotecan|mafodotin|ravtansine|soravtansine|rezetecan|brengitecan|ozogamicin|tesirine|samrotecan|pelitecan|emtansine|duocarmazine|ecteribulin|botidotin|adizutecan)|(deruxtecan|vedotin|govitecan|tirumotecan|mafodotin|soravtansine|rezetecan|brengitecan|ozogamicin|tesirine|samrotecan|emtansine|duocarmazine|botidotin|adizutecan)|antibody[- ]?drug conjugate|\bADC\b|Enhertu|Padcev|Trodelvy|Datroway|" + ADC),
    ("bi", r"bi-?specific|tri-?specific|multi-?specific|dual[- ]?antibody|bsAb|T[- ]cell engager|\bBiTE\b|blinatumomab|teclistamab|talquetamab|elranatamab|linvoseltamab|glofitamab|mosunetuzumab|epcoritamab|odronextamab|tarlatamab|ivonescimab|cadonilimab|pumitamig|volrustomig|rilvegostomig|sabestomig|lutikizumab|ozoralizumab|lunsekimig|catequentinib-bi|obrixtamig|izalontamab|zenocutuzumab|petosemtamab|ficerafusp|tebotelimab|iparomlimab|erfonrilimab|xaluritamig|pasritamig|cevostamab|denecimig|\bMim8\b|tebentafusp|brenetafusp|" + BI),
    ("glp", r"\bGLP-?1|glucagon-like|glutide\b|tirzepatide|orforglipron|glipron\b|retatrutide|cagrilintide|CagriSema|maridebart|MariTide|amycretin|eloralintide|petrelintide|amylin|exenatide|HRS-?9531|HRS-?7535|HS-?20094|ecnoglutide|XW003|VK2735|mazdutide|survodutide|pemvidutide|efsitora|danuglipron|HDM1002|HDM1005|RAY1225|Ozempic|Wegovy|Mounjaro|Zepbound|LY3437943|LY3502970|bofanglutide|supaglutide|semaglutid|liraglutid"),
    ("deg", r"PROTAC|degrader|degestrant\b|deg\b|molecular glue|(zomide|domide)\b(?<!thalidomide)(?<!lenalidomide)(?<!pomalidomide)|iberdomide|mezigdomide|golcadomide|BGB-?16673|bexobrutideg|NX-?5948|ARV-?\d+|KT-?\d{3}\b|vepdegestrant|BMS-?986365|luxdegalutamide|HSK29116|HRS-?5041|cemsidomide"),
    ("mab", r"mab\b|\bAK1(05|11|17|20)\b|SHR-?(1209|1314|1316|1819|1905|1918|A1904)|HLX(04|10|11|13|14|22|26)\b|IBI3(02|05|11|12|28)\b|QX00\dN|CM(310|326|338|369)\b|monoclonal|\banti-?(PD-?L?1|VEGF|HER2|CD\d+|IL-?\d+\w*|TIGIT|EGFR|TSLP|CTLA-?4|LAG-?3|IgE|FcRn)\b|immunoglobulin|cept\b|efgartigimod|gimod\b|PD-?1 (inhibitor|antibod|blockade)|Keytruda|Opdivo|Dupixent|botulinum|fusion protein"),
]
R = [(k, re.compile(p, re.I)) for k, p in RAW]
# these words also count when they stand in the description of the drug
DESC = {"adc": r"antibody[- ]?drug conjugate|\bADC\b", "bi": r"bi-?specific|tri-?specific", "cell": r"chimeric antigen receptor|\bCAR-?T\b", "gene": r"gene therapy|\bAAV\d?|gene editing", "rna": r"\bsiRNA\b|antisense", "deg": r"\bPROTAC\b|protein degrader", "radio": r"radioligand|radiolabel"}
DR = [(k, re.compile(p, re.I)) for k, p in DESC.items()]
CART = re.compile(r"CAR-?\s?(T|NK)\b|chimeric antigen", re.I)
IGN = re.compile(r"placebo|saline|vehicle|sham|dextrose|standard of care", re.I)

AR = [(k, re.compile(p, re.I)) for k, p in [
    ("blood", r"leuk(a|e)*mia|lymphoma|myeloma|myelodysplas|myelofibros|\bAML\b|\bALL\b|\bCLL\b|\bDLBCL|\bMDS\b|hematolog\w* (malig|neopl|cancer)|haematolog\w* malig|myeloprolif|polycythemia vera|waldenstr|mastocytosis|plasma cell|amyloidosis AL|\bAL amyloid|graft.versus.host|\bGVHD|stem cell transplant|\bHSCT|histiocyt"),
    ("solid", r"cancer|carcinom|tumou?r|neoplas|sarcom|melanom|gliom|glioblast|metasta|malignan|\bNSCLC|\bSCLC|\bESCC\b|\bHCC\b|\bCRC\b|\bmCRPC|\bTNBC\b|blastoma|mesotheliom|thymoma|adenocarc|oncolog|\bGIST\b|desmoid|neurofibrom|meningiom|chordoma"),
    ("meta", r"obes|overweight|diabet|weight (loss|manage|reduc)|\bT2DM|\bT1D|insulin|hyperglyc|prader|hypoglyc"),
    ("rare", r"haemophil|hemophil|sickle|thalass|duchenne|muscular dystroph|spinal muscular|cystic fibrosis|gaucher|fabry|pompe|mucopolysacch|huntington|phenylketon|achondroplas|rett syn|angelman|dravet|lennox|lysosomal|hereditary|inherited|congenital|wilson|porphyr|friedreich|transthyretin|\bATTR|urea cycle|von willebrand|epidermolysis|niemann|batten|leukodystroph|ataxia|hypophosph|alport|nocturnal h(a|e)*moglob|\bPNH\b|growth hormone def|genetic"),
    ("eye", r"macular|retin(a|o|al|itis)|glaucom|ophthal|uveitis|dry eye|myopia|ocular|cataract|conjunctiv|keratit|\beye|vision|cornea|presbyop|blephar"),
    ("immune", r"arthrit|psoria|lupus|crohn|ulcerative colitis|inflammatory bowel|\bIBD\b|eczema|atopic derm|spondyl|sjogren|sjögren|myasthenia|multiple sclerosis|hidradenitis|vitiligo|alopecia|pemphig|vasculit|urticaria|autoimmun|scleros(is|ing) (systemic|cholang)|systemic sclerosis|scleroderma|dermatitis|celiac|thyroid eye|graves|eosinophil|myositis|immune thrombocyt|\bITP\b|CIDP|neuromyelitis|food allerg|allerg|polymyalgia|behcet|igg4|prurigo|hashimoto"),
    ("resp", r"asthma|\bCOPD|chronic obstructive|pulmonary fibro|bronchi|\bIPF\b|pulmonary (arterial )?hyperten|\bcough|respiratory distress|sleep apnea|sleep apnoea|rhinit|sinusit|lung disease|interstitial lung"),
    ("neuro", r"alzheimer|parkinson|dementia|epilep|seizure|migraine|headache|stroke|amyotrophic|\bALS\b|neuropath|neuralg|cognitive|narcolep|tremor|brain injury|spinal cord|cerebral|restless leg|dystonia|traumatic brain|hemorrhage, intra|subarach"),
    ("psych", r"depress|schizophren|bipolar|anxiety|psychos|psychiat|\bPTSD|post.?traumatic|autis|\bADHD|attention.deficit|insomnia|addict|alcohol|opioid.use|substance use|cocaine|smok|nicotine|cannabis|obsessive|suicid|binge"),
    ("infect", r"infect|\bHIV|hepatitis [bcd]\b|\bHBV|\bHCV|influenz|covid|sars-cov|malaria|tubercul|pneumonia|\bRSV\b|respiratory syncytial|sepsis|bacter|fung|candid|asperg|herpes|zoster|papilloma|\bHPV|dengue|cholera|meningo|pneumococ|typhoid|ebola|mpox|syphilis|gonorr|clostrid|helicobacter|pylori|cytomegalo|\bCMV|measles|polio|rabies|chikung|schisto|helminth|leishman|lyme|norovirus|vaccin"),
    ("cardio", r"\bCKD\b|cardi|heart|hyperten|atrial|coronary|myocard|lipid|cholester|triglycer|atheros|vascular|thrombo|embol|kidney|renal|nephro|dialysis|iga neph|glomerul|aortic|lipoprotein|anemia|anaemia|hyperkal|hyperphosph|angina|claudication|proteinuria"),
    ("liver", r"hepat|liver|cirrho|\bMASH|\bNASH|steato|cholang|biliary|gastr|bowel|colitis|constipat|pancreat|reflux|esophag|diarr|gerd|colonosc|short bowel|gut|nausea|fistula|ileus"),
    ("pain", r"\bpain|analges|an(a)?esth|nerve block|sedat|emergence|delirium|osteoarthritis|fibromyalgia"),
]]


# given beside the tested drug, never the point of the trial
BACK = re.compile(r"dexamethasone|prednis|(cis|carbo|oxali)platin|taxel|cyclophosph|fludarab|lymphodeplet|capecitab|gemcitab|pemetrexed|etoposide|irinotec|doxorub|epirub|eribulin|vinorel|fluorouracil|leucovorin|folinic|\\b5-?FU|S-1\\b|tegafur|temozol|chemother|metformin|antihistamine|paracetamol|acetaminophen|methotrex|atropin|laboratory|biopsy|questionnaire|steroid|regimen|background|investigator|physician|comparator|control|usual care|observation|radiat|oral capsule|matching|lot \\d|marketed|drug [a-c]$|treatment|cohort|midazolam|itraconazole|bortezomib|lenalidomid|pomalidomid|ponatinib|multivalent|patients|phase$|intramuscular|moxifloxacin|modified t cell|cell therapy$|vaccine_", re.I)


# sold drugs turn up as comparators in other companies' trials: only the owner's own trials count
OWNED = [(re.compile(p, re.I), o) for p, o in [
    (r"pembroliz|keytruda|gardasil", "Merck"), (r"atezoliz|obinutuz|ranibiz|emtansine|ocreliz|baloxavir", "Roche"), (r"nivolumab|ipilimumab", "Bristol Myers"), (r"durvalumab|osimertinib|rosuvast", "AstraZeneca"), (r"semaglutid|liraglut", "Novo Nordisk"), (r"tirzepat|dulaglut|imlunestrant|abemacic", "Lilly"),
    (r"dupilumab", "Regeneron|Sanofi"), (r"aflibercept", "Regeneron|Bayer"), (r"ustekinumab|daratumumab|guselkumab", "J&J"), (r"adalimumab|risankiz|upadacit", "AbbVie"), (r"govitecan", "Gilead"), (r"deruxtecan|DS-?8201", "Daiichi Sankyo|AstraZeneca"), (r"tislelizumab|zanubrutinib", "BeOne"), (r"febuxostat|ramelteon|enoxaparin|apixaban|warfarin|aspirin", "-")]]


def kind_of(n):
    """Kind of one drug from its name alone; None if the name does not say."""
    return next((k for k, r in R if r.search(n)), None)


def sort(s):
    """Record of the v2 API -> (disease, kind)."""
    p = s["protocolSection"]
    ti = p["identificationModule"].get("briefTitle", "")
    iv = [i for i in p.get("armsInterventionsModule", {}).get("interventions", []) if i.get("type") in ("DRUG", "BIOLOGICAL", "GENETIC", "COMBINATION_PRODUCT", "RADIATION", None)]
    nm = " ; ".join([i.get("name", "") + " " + " ".join(i.get("otherNames", [])) for i in iv if not IGN.search(i.get("name", ""))])
    tx = nm + " ; " + ti
    kind = next((k for k, r in R if r.search(nm if k in ("cell", "vac") else tx)), None) or ("cell" if CART.search(ti) else None)
    if kind in (None, "mab", "glp"):
        ds = " ".join((i.get("description") or "")[:400] for i in iv[:3])
        kind = next((k for k, r in DR if r.search(ds)), None) or kind
    kind = kind or "small"
    cm = p.get("conditionsModule", {})
    for t in (" ; ".join(cm.get("conditions", [])), ti, " ; ".join(cm.get("keywords", []))):
        a = next((k for k, r in AR if r.search(t)), None)
        if a:
            break
    return a or "other", kind
