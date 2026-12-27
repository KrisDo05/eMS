"""Selectable project structures; existing projects retain their original paths."""
GUIDE_TREE = {
    "00_COM": [
        "00.00_Project_Info",
        "00.01_Master_Timeline",
        "00.02_Document_Register",
        "00.03_Meetings_And_Actions",
        "00.04_Issues_And_Changes"
    ],
    "01_Customer": [
        "01.00_Customer_Requirements",
        "01.01_Customer_Standards",
        "01.02_Product_And_Process_Data",
        "01.03_Site_Information"
    ],
    "02_SALES": [
        "02.00_RFQ_And_Tender",
        "02.01_Quotation_And_Proposal",
        "02.02_Negotiation_And_Contract",
        "02.03_Project_Handover"
    ],
    "03_SOL": [
        "03.00_Feasibility_Study",
        "03.01_Concept_And_Process_Flow",
        "03.02_Capacity_And_Cycle_Time",
        "03.03_System_Architecture",
        "03.04_Technical_Solution"
    ],
    "04_PUR": [
        "04.00_Supplier_RFQ",
        "04.01_Supplier_Evaluation",
        "04.02_Purchase_Request_And_Order",
        "04.03_Supplier_Documents",
        "04.04_Delivery_Tracking"
    ],
    "05_SIM": [
        "05.00_Input_Models",
        "05.02_Cycle_Time_Validation",
        "05.03_Simulation_Reports"
    ],
    "06_LAYOUT": [
        "06.00_Input",
        "06.01_2D",
        "06.02_3D",
        "06.03_Release"
    ],
    "07_MEC": [
        "07.00_Input",
        "07.01_Concept",
        "07.02_Calculation",
        "07.03_3D",
        "07.04_2D",
        "07.05_Fluid_Power",
        "07.06_BOM",
        "07.07_Release"
    ],
    "08_ELE": [
        "08.00_Electrical_Architecture_And_Calculation",
        "08.01_Electrical_Schematics_And_Panel",
        "08.02_IO_Devices_And_Network",
        "08.03_Machine_Safety",
        "08.04_Cable_And_Wiring",
        "08.05_Electrical_BOM",
        "08.06_Release"
    ],
    "09_PROG": [
        "09.00_System_Sequence_And_Interface",
        "09.01_PLC",
        "09.02_HMI",
        "09.03_Robot",
        "09.04_SCADA",
        "09.05_Vision",
        "09.06_AGV_AMR",
        "09.07_Internal_Integration_Test",
        "09.08_Release"
    ],
    "10_WKS": [
        "10.00_Fabrication_And_Assembly",
        "10.01_Panel_Build_And_Wiring",
        "10.02_Pre_FAT",
        "10.03_FAT",
        "10.04_Punch_List_And_Retest",
        "10.05_Packing_And_Shipment"
    ],
    "11_SITE": [
        "11.00_Site_Readiness",
        "11.01_Installation_And_Assembly",
        "11.02_Wiring_And_IO_Check",
        "11.03_Commissioning",
        "11.04_Adjustment_And_Optimization",
        "11.05_SAT",
        "11.06_Production_Trial",
        "11.07_Training_And_Handover",
        "11.08_Project_Closing"
    ],
    "12_Service": [
        "12.00_Service_Handover",
        "12.01_Warranty_And_Support",
        "12.02_Fault_And_Repair_History",
        "12.03_Preventive_Maintenance",
        "12.04_Modifications_And_Updates"
    ],
    "99_Archive": []
}
GUIDE_PROFILE = "team-guide-2026-12-17"
LEGACY_PROFILE = "legacy-1.3"
GUIDE_INFO = "00_COM/00.00_Project_Info"
LEGACY_INFO = "00. COM/00.00. Project Info"
GUIDE_SITE = "11_SITE/11.09_Site_Management"
LEGACY_SITE = "10. SITE/10.06. Site Management"


# Issue purpose is independent of document status and revision. Only fixed stage
# folders are generated; revision and format folders are created when needed.
RELEASE_FOLDERS = {
    "06_LAYOUT": "06.03_Release", "07_MEC": "07.07_Release",
    "08_ELE": "08.06_Release", "09_PROG": "09.08_Release",
}
RELEASE_STAGES = ("01_Preliminary", "02_Review", "03_Approval", "04_Build", "05_AsBuilt")
def release_subfolders(profile, section, child):
    return RELEASE_STAGES if profile == GUIDE_PROFILE and RELEASE_FOLDERS.get(section) == child else ()

# Optional fluid-power branches. Selection is project-specific, not a fixed tree.
FLUID_PARENT = "07.05_Fluid_Power"
FLUID_SYSTEMS = ("Pneumatic", "Hydraulic", "Vacuum")

def normalize_fluid_systems(systems=()):
    selected=tuple(systems)
    if any(not isinstance(name,str) or name not in FLUID_SYSTEMS for name in selected) or len(set(selected))!=len(selected):
        raise ValueError("Select valid, unique fluid power systems.")
    return tuple(name for name in FLUID_SYSTEMS if name in selected)

def fluid_subfolders(profile,section,child,systems=()):
    if profile==GUIDE_PROFILE and section=="07_MEC" and child==FLUID_PARENT:
        return normalize_fluid_systems(systems)
    return ()
