
DATASET_FILENAME = "global_cattle_disease_detection_dataset.csv"

TARGET_COLUMN = "Disease_Status"


# --------------------------------------------------
# CATEGORICAL FEATURES
# --------------------------------------------------

CATEGORICAL_FEATURES = [
    "Breed",
    "Climate_Zone",
    "Management_System",
    "Lactation_Stage",
    "Feed_Type",
    "Season"
]


# --------------------------------------------------
# NUMERICAL FEATURES
# --------------------------------------------------

NUMERICAL_FEATURES = [
    "Age_Months",
    "Weight_kg",
    "Parity",
    "Days_in_Milk",
    "Feed_Quantity_kg",
    "Water_Intake_L",
    "Walking_Distance_km",
    "Grazing_Duration_hrs",
    "Rumination_Time_hrs",
    "Resting_Hours",
    "Body_Temperature_C",
    "Heart_Rate_bpm",
    "Respiratory_Rate",
    "Ambient_Temperature_C",
    "Humidity_percent",
    "Housing_Score",
    "Milk_Yield_L",
    "Previous_Week_Avg_Yield",
    "Body_Condition_Score",
    "Milking_Interval_hrs",

    # Binary vaccination features
    "FMD_Vaccine",
    "Brucellosis_Vaccine",
    "HS_Vaccine",
    "BQ_Vaccine",
    "Anthrax_Vaccine",
    "IBR_Vaccine",
    "BVD_Vaccine",
    "Rabies_Vaccine"
]


# --------------------------------------------------
# ALL ORIGINAL DATASET FEATURES
# --------------------------------------------------

FEATURE_COLUMNS = (
    CATEGORICAL_FEATURES
    + NUMERICAL_FEATURES
)


# --------------------------------------------------
# EXCLUDED FEATURES
# --------------------------------------------------

EXCLUDED_FEATURES = [
    "Cattle_ID",
    "Farm_ID",
    "Date",
    "Region",
    "Country"
]


# --------------------------------------------------
# FINAL MODEL FEATURES
# --------------------------------------------------

MODEL_FEATURES = [
    column
    for column in FEATURE_COLUMNS
    if column not in EXCLUDED_FEATURES
]


# --------------------------------------------------
# REQUIRED DATASET COLUMNS
# --------------------------------------------------

REQUIRED_COLUMNS = (
    [
        "Cattle_ID",
        "Farm_ID",
        "Date",
        "Region",
        "Country"
    ]
    + FEATURE_COLUMNS
    + [TARGET_COLUMN]
)
