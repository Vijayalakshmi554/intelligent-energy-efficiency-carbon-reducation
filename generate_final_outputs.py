from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pptx import Presentation
from pptx.util import Inches, Pt as PptPt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

base = Path(__file__).resolve().parent
base.mkdir(exist_ok=True)

paper = Document()
paper.styles['Normal'].font.name = 'Calibri'
paper.styles['Normal'].font.size = Pt(11)

para = paper.add_paragraph()
para.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = para.add_run('Intelligent Energy Efficiency Assessment and Carbon Reduction Using Machine Learning')
run.bold = True
run.font.size = Pt(20)

paper.add_paragraph('Conference Draft Paper')
paper.add_paragraph('')
paper.add_heading('Abstract', level=1)
abstract = (
    'Energy consumption optimization is a critical challenge in residential and commercial buildings, '
    'where inefficient usage patterns contribute to increased operational cost and environmental impact. '
    'This paper presents an intelligent energy efficiency assessment framework that combines machine learning-based '
    'prediction, anomaly detection, and carbon impact estimation to support sustainable energy management. '
    'The proposed system analyzes appliance-level energy consumption data and environmental variables such as '
    'temperature, humidity, wind speed, and visibility to predict energy use and classify efficiency levels. '
    'The model also identifies abnormal consumption patterns and provides actionable recommendations for reducing '
    'unnecessary energy use and carbon emissions. The framework is implemented as a web-based dashboard integrated '
    'with a FastAPI backend, enabling real-time prediction and decision support. Experimental evaluation demonstrates '
    'that the system can estimate energy consumption patterns and provide meaningful recommendations for improving '
    'efficiency and reducing environmental footprint.'
)
for sentence in abstract.split('. '):
    if sentence.strip():
        paper.add_paragraph(sentence.strip() + '.')

paper.add_paragraph('')

sections = [
    ('1. Introduction', 'Modern buildings generate large amounts of energy-use data through sensors, smart meters, and environmental monitoring systems. Efficient energy management is increasingly important because residential and commercial consumption directly impacts electricity bills, service reliability, and carbon emissions. Traditional rule-based monitoring methods are often inadequate because they cannot capture complex relationships between environmental conditions, appliance usage, and abnormal consumption behaviors. Machine learning offers a promising approach for predicting energy demand and identifying inefficient or unusual patterns. The proposed system integrates predictive modeling, anomaly detection, and carbon estimation into a unified decision-support framework delivered through a web dashboard.'),
    ('2. Literature Survey', 'Recent studies emphasize the role of machine learning in smart-building energy prediction and anomaly detection. Candanedo et al. demonstrated that appliance energy use can be modeled using environmental and household variables. Huotari et al. highlighted the value of machine learning for smart-building energy optimization, while Vu et al. and Husin et al. showed strong performance of regression-based models in residential energy estimation. Additional studies focused on domestic forecasting, abnormality detection, and web-based monitoring systems, confirming the need for intelligent and interactive decision-support platforms.'),
    ('3. Methodology', 'The system uses the Appliances Energy Prediction dataset from the UCI Machine Learning Repository. The framework includes data ingestion, preprocessing, feature engineering, model training, energy prediction, efficiency assessment, carbon estimation, anomaly detection, and recommendation generation. A FastAPI backend exposes REST endpoints for health checks, summary analytics, predictions, and dashboard data integration. The web interface visualizes summary cards, charts, prediction values, and anomaly alerts for end users.'),
    ('4. Implementation', 'The implementation is built with Python, pandas, scikit-learn, FastAPI, and a frontend dashboard using HTML, CSS, and JavaScript. The prediction model estimates appliance energy use using environmental inputs, temporal features, and historical observations. The system categorizes consumption as Efficient, Normal, or High and estimates associated CO2 emissions. The recommendation engine converts these outputs into actionable guidance for reducing consumption and improving efficiency.'),
    ('5. Results and Discussion', 'The experimental results show that the system successfully processes energy data and provides useful insights through summary metrics, prediction outputs, and anomaly detection. Dashboard analytics present total energy use, CO2 impact, and anomaly counts for decision support. The prediction pipeline can estimate energy demand under different conditions, enabling users to assess whether current behavior is efficient or likely to create excessive consumption.'),
    ('6. Conclusion', 'This paper presents an intelligent energy efficiency assessment framework that integrates prediction, anomaly detection, and carbon estimation into a practical web-based dashboard. The solution supports sustainable energy management in residential and smart-building environments and provides meaningful recommendations for reducing waste and environmental impact. Future work may extend the system through additional sensor integration, longer forecasting windows, and improved optimization logic.')
]
for title, content in sections:
    paper.add_heading(title, level=1)
    paper.add_paragraph(content)

paper.add_heading('References', level=1)
refs = [
    '[1] L. M. Candanedo, V. Feldheim, and D. Deramaix, “Data driven prediction models of energy use of appliances in a low-energy house,” Energy and Buildings, vol. 140, pp. 81–97, 2017.',
    '[2] M. Huotari, A. Malhi, and K. Främling, “Machine Learning Applications for Smart Building Energy Utilization: A Survey,” Archives of Computational Methods in Engineering, vol. 31, no. 5, pp. 2537–2556, 2024.',
    '[3] T. Vu et al., “Comparative Analysis of Regression Models for Household Appliance Energy Consumption Prediction using Extreme Gradient Boosting,” in 2023 33rd Australasian Universities Power Engineering Conference (AUPEC), 2023.',
    '[4] N. S. I. M. Husin et al., “Machine Learning Regression Approach for Estimating Energy Consumption of Appliances in Smart Home,” in 2023 Al-Sadiq International Conference on Communication and Information Technology (AICCIT), pp. 229–233, 2023.',
    '[5] A. Talwariya et al., “Domestic Energy Consumption Forecasting using Machine Learning,” in 2022 7th International Conference on Smart and Sustainable Technologies (SpliTech), 2022.',
    '[6] P. Vijayan, “Energy Consumption Prediction in Low Energy Buildings using Machine Learning and Artificial Intelligence for Energy Efficiency,” in 2022 8th International Youth Conference on Energy (IYCE), 2022.',
    '[7] M. Bahij et al., “A Review on the Prediction of Energy Consumption in the Industry Sector Based on Machine Learning Approaches,” in 2021 4th International Symposium on Advanced Electrical and Communication Technologies (ISAECT), 2021.',
    '[8] B. S. Alotaibi et al., “A novel approach to estimate building electric power consumption based on machine learning method: toward net-zero energy, low carbon and smart buildings,” International Journal of Low-Carbon Technologies, vol. 19, pp. 2335–2345, 2024.',
    '[9] Y. Kodali and Y. V. P. Kumar, “Abnormality Detection in Smart Home Energy Consumption by Statistical, Machine Learning, and Deep Learning Approaches,” in 2025 17th International Conference on Information Technology and Electrical Engineering (ICITEE), 2025.',
    '[10] E. Irmak, H. I. Bulbul, A. Köse, and A. Calpbinici, “A Web-Based Real-Time Industrial Energy Monitoring System,” in 2013 4th International Conference on Power Engineering, Energy and Electrical Drives (POWERENG), 2013.'
]
for ref in refs:
    paper.add_paragraph(ref)

paper.save(base / 'conference_paper_final.docx')

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blue = RGBColor(12, 32, 70)
light = RGBColor(234, 240, 248)
text = RGBColor(30, 30, 30)
white = RGBColor(255, 255, 255)

def add_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_title(slide, title, color):
    box = slide.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(12), Inches(0.8))
    tf = box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = PptPt(24)
    p.font.bold = True
    p.font.color.rgb = color

# Title slide
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, blue)
add_title(slide, 'Intelligent Energy Efficiency Assessment and Carbon Reduction', white)
box = slide.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(7.2), Inches(2.5))
tf = box.text_frame
for i, line in enumerate([
    'Smart Building Energy Analytics and Decision Support',
    'Project: Intelligent Energy Efficiency',
    'Objective: Predict usage, detect anomalies, and reduce carbon impact'
]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.text = line
    p.font.size = PptPt(21)
    p.font.color.rgb = white

# Content slides
slides = [
    ('Problem Statement', [
        'Residential and commercial buildings consume energy inefficiently due to dynamic usage patterns.',
        'Traditional monitoring lacks forecasting ability and real-time anomaly detection.',
        'Unnecessary consumption increases electricity bills and carbon emissions.',
        'Decision makers need clear, actionable insights to improve sustainability.'
    ], light),
    ('Project Objectives', [
        'Predict appliance energy consumption using environmental and temporal features.',
        'Assess efficiency levels and detect abnormal usage behaviour.',
        'Estimate CO2 impact and generate practical recommendations.',
        'Deliver the solution through an interactive web dashboard.'
    ], white),
    ('System Architecture', [
        'Dashboard → FastAPI Backend → Data Processing',
        'Prediction models + anomaly detection + carbon analysis',
        'Recommendation engine → insights and alerts',
        'User-friendly visualization and decision support'
    ], light),
    ('Methodology', [
        'Collect environmental and energy data from the appliance dataset.',
        'Preprocess and engineer relevant features.',
        'Train predictive models and detect anomalies.',
        'Generate recommendations and estimate CO2 impact.'
    ], blue),
    ('Results and Impact', [
        'Dashboard summarizes total energy usage and CO2 emissions.',
        'Efficiency is classified as Efficient, Normal, or High.',
        'Anomaly detection highlights unusual consumption patterns.',
        'Recommendations help reduce waste and improve sustainability.'
    ], white),
    ('Conclusion', [
        'The project combines prediction, anomaly detection, and sustainability metrics.',
        'It converts raw energy data into actionable insight.',
        'Suitable for demo, research, and real-world smart building systems.'
    ], blue)
]

for title, items, bg in slides:
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    add_bg(slide, bg)
    add_title(slide, title, white if bg == blue else text)
    box = slide.shapes.add_textbox(Inches(0.9), Inches(1.6), Inches(11.2), Inches(4.7))
    tf = box.text_frame
    for item in items:
        p = tf.paragraphs[0] if not tf.paragraphs[0].text else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.bullet = True
        p.font.size = PptPt(22)
        p.font.color.rgb = white if bg == blue else text

prs.save(base / 'conference_presentation.pptx')
print('CREATED:', str(base / 'conference_paper_final.docx'))
print('CREATED:', str(base / 'conference_presentation.pptx'))
