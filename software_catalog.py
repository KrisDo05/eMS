"""Expanded curated engineering-tool catalog.

These are storage presets, including legacy environments. A name does not imply
installation, licensing, current vendor support, or native-file compatibility.
The stable target directories remain the same; tool types are UI-only filters.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Group:
    target: str
    kind: str
    paths: tuple
    description: str
    vi: str
    entries: tuple

GROUPS = []
def group(target,kind,paths,description,vi,rows):
    entries=tuple(tuple(line.strip().split("|")) for line in rows.strip().splitlines() if line.strip())
    assert all(len(row)==2 for row in entries)
    GROUPS.append(Group(target,kind,tuple(paths.split()) if paths else (),description,vi,entries))

# Simulation / digital factory / commissioning.
group("SIM","Robot simulation","Cell Models Controller Programs Tool_Frames Cycle_Time Export Backup",
      "Robot cell simulation, offline programs, virtual controller and reach/cycle-time studies.",
      "Mô phỏng cell robot, chương trình offline, bộ điều khiển ảo, kiểm tra vùng với và chu kỳ.", """
Stäubli Robotics Suite|Staubli_SRS
Epson RC+|Epson_RC_Plus
DENSO WINCAPS III|WINCAPS_III
Mitsubishi RT ToolBox3|RT_ToolBox3
OMRON ACE|Omron_ACE
DobotStudio Pro|DobotStudio_Pro
Delfoi Robotics|Delfoi_Robotics
ArtiMinds RPS|ArtiMinds_RPS
Octopuz|Octopuz
Robotmaster|Robotmaster
SprutCAM X Robot|SprutCAM_Robot
CoppeliaSim|CoppeliaSim
Webots|Webots
Gazebo|Gazebo
NVIDIA Isaac Sim|Isaac_Sim
MATLAB Robotics System Toolbox|MATLAB_Robotics
""")
group("SIM","Factory simulation","Input_Data Models Flow Experiments Results Export Backup",
      "Material-flow or discrete-event model, input assumptions, experiments and throughput results.",
      "Mô hình dòng vật liệu, dữ liệu đầu vào, thí nghiệm và kết quả năng suất.", """
Rockwell Arena|Arena
Simio|Simio
SIMUL8|SIMUL8
ProModel|ProModel
Lanner WITNESS|WITNESS
JaamSim|JaamSim
SIMSCRIPT|SIMSCRIPT
Demo3D|Demo3D
""")
group("SIM","Virtual commissioning","Project Plant_Model PLC_Interface Signals Tests Reports Backup",
      "Virtual commissioning model with controller interface, signal mapping and documented tests.",
      "Mô hình chạy thử ảo, giao diện PLC, ánh xạ tín hiệu và hồ sơ kiểm thử.", """
Siemens S7-PLCSIM Advanced|PLCSIM_Advanced
Siemens S7-PLCSIM|PLCSIM
Rockwell FactoryTalk Logix Echo|Logix_Echo
Rockwell Emulate3D|Emulate3D
MapleSim|MapleSim
Simulink|Simulink
OpenModelica|OpenModelica
""")
group("SIM","FEA / CFD / multiphysics","Models Inputs Boundary_Conditions Study Results Reports Export",
      "Engineering analysis source models, assumptions, load/boundary conditions, solver studies and results.",
      "Mô hình phân tích, giả thiết, tải và điều kiện biên, bài toán mô phỏng và kết quả.", """
ANSYS Mechanical|ANSYS_Mechanical
ANSYS Fluent|ANSYS_Fluent
ANSYS CFX|ANSYS_CFX
COMSOL Multiphysics|COMSOL
Abaqus|Abaqus
MSC Adams|MSC_Adams
Altair HyperWorks|HyperWorks
Altair SimSolid|SimSolid
Simcenter 3D|Simcenter_3D
Simcenter STAR-CCM+|STAR_CCM
SOLIDWORKS Simulation|SW_Simulation
SOLIDWORKS Flow Simulation|SW_Flow
Autodesk CFD|Autodesk_CFD
Autodesk Nastran In-CAD|Nastran_InCAD
OpenFOAM|OpenFOAM
CalculiX|CalculiX
Elmer FEM|Elmer
""")
group("SIM","Circuit simulation","Schematics Models Simulation Results Reports Export",
      "Electrical or electronic simulation models, schematics, test cases and output waveforms.",
      "Mô hình mô phỏng điện/điện tử, sơ đồ, trường hợp thử và dạng sóng kết quả.", """
LTspice|LTspice
NI Multisim|Multisim
Proteus Design Suite|Proteus
PLECS|PLECS
PSIM|PSIM
Simscape Electrical|Simscape_Electrical
TINA-TI|TINA_TI
""")

# CAD and layout: keep native projects together; no forced version folders.
group("LAYOUT / 2D","2D CAD","",
      "Native 2D layout and drawing references; keep the original CAD project structure together.",
      "Bản vẽ layout 2D và tham chiếu; giữ nguyên cấu trúc dự án CAD gốc.", """
DraftSight|DraftSight
BricsCAD|BricsCAD
ZWCAD|ZWCAD
GstarCAD|GstarCAD
ProgeCAD|ProgeCAD
nanoCAD|nanoCAD
QCAD|QCAD
LibreCAD|LibreCAD
Autodesk Factory Design Utilities|Factory_Design
Bentley MicroStation|MicroStation
""")
group("LAYOUT / 3D","Factory / facility design","",
      "Native facility layout, equipment placement and linked models; preserve assembly references.",
      "Layout nhà xưởng, bố trí thiết bị và mô hình liên kết; giữ nguyên tham chiếu lắp ráp.", """
Autodesk Factory Design Utilities|Factory_Design
Autodesk Revit|Revit
Autodesk Navisworks|Navisworks
SketchUp|SketchUp
BricsCAD|BricsCAD
Siemens Process Designer|Process_Designer
Dassault DELMIA|DELMIA
Bentley OpenPlant Modeler|OpenPlant
AVEVA E3D Design|AVEVA_E3D
Hexagon Smart 3D|Smart_3D
""")
group("MEC / 3D","3D CAD","",
      "Native mechanical 3D parts, assemblies and linked models; preserve references and native project organization.",
      "Chi tiết cơ khí 3D, cụm lắp ráp và mô hình liên kết; giữ nguyên tham chiếu dự án gốc.", """
Onshape|Onshape
Rhino 3D|Rhino
BricsCAD|BricsCAD
ZWCAD|ZWCAD
GstarCAD|GstarCAD
IronCAD|IronCAD
Alibre Design|Alibre
ZW3D|ZW3D
TopSolid|TopSolid
SpaceClaim|SpaceClaim
Shapr3D|Shapr3D
T-FLEX CAD|T_FLEX
OpenSCAD|OpenSCAD
Autodesk Alias|Alias
""")
group("MEC / 2D","2D CAD","",
      "Native detail and manufacturing drawings with linked references; retain drawing project structure.",
      "Bản vẽ chi tiết và chế tạo, giữ nguyên các tham chiếu và cấu trúc dự án gốc.", """
DraftSight|DraftSight
BricsCAD|BricsCAD
ZWCAD|ZWCAD
GstarCAD|GstarCAD
ProgeCAD|ProgeCAD
nanoCAD|nanoCAD
QCAD|QCAD
LibreCAD|LibreCAD
Onshape|Onshape
ZW3D|ZW3D
TopSolid|TopSolid
IronCAD|IronCAD
Alibre Design|Alibre
""")
group("MEC / 3D","CAM / tooling","Project Models Tool_Library Toolpaths Postprocessors Export Backup",
      "CAM project, stock/setup, tooling, toolpaths and postprocessed output; retain release snapshots.",
      "Dự án CAM, phôi/gá đặt, thư viện dao, đường chạy dao và file xuất; lưu bản phát hành.", """
Mastercam|Mastercam
Siemens NX CAM|NX_CAM
Autodesk PowerMill|PowerMill
Autodesk FeatureCAM|FeatureCAM
SolidCAM|SolidCAM
CAMWorks|CAMWorks
 hyperMILL|hyperMILL
GibbsCAM|GibbsCAM
ESPRIT CAM|ESPRIT
VERICUT|VERICUT
Fusion Manufacturing|Fusion_CAM
""")
group("MEC / Fluid Power","Fluid power","Project Circuit Component_Library Calculation Reports Backup",
      "Fluid power project, pneumatic or hydraulic circuit, component library, calculation and supporting reports.",
      "Dự án lưu chất, sơ đồ khí nén/thủy lực, thư viện linh kiện, tính toán và báo cáo.", """
Bosch Rexroth Scheme Editor|Rexroth_Scheme_Editor
Festo FluidDraw|FluidDraw
Festo Pneumatic Sizing|Festo_Sizing
SMC Model Selection Software|SMC_Selection
SMC Pneumatic Circuit Diagram Creation Program|SMC_Circuit
Simcenter Amesim|Amesim
Simscape Fluids|Simscape_Fluids
""")

# Electrical design / panel / power / electronics.
group("ELE / Design","Electrical CAD","Project Library Schematics Panel Reports Export Backup",
      "Electrical CAD project, symbols and macro library, panel/wiring drawings, reports and backups.",
      "Dự án ECAD, thư viện ký hiệu/macro, tủ điện, sơ đồ đấu dây, báo cáo và sao lưu.", """
Zuken E3.series|E3_Series
IGE+XAO SEE Electrical Expert|SEE_Expert
PCSCHEMATIC Automation|PCSCHEMATIC
COMOS|COMOS
Siemens Capital|Capital
Bentley promis.e|promis_e
SkyCAD Electrical|SkyCAD
QElectroTech|QElectroTech
ProfiCAD|ProfiCAD
AutoCAD MEP|AutoCAD_MEP
""")
group("ELE / Design","Panel / device selection","Project Selection Calculation BOM Datasheets Export",
      "Panel and electrical device selection documents, sizing records, bills of material and vendor data.",
      "Hồ sơ chọn thiết bị và tủ điện, tính toán, BOM, datasheet và file xuất.", """
Siemens SIMARIS design|SIMARIS
Schneider EcoStruxure Power Design - Ecodial|Ecodial
ABB DOC|ABB_DOC
Eaton xSpider|xSpider
Eaton CurveSelect|CurveSelect
Rittal RiPanel|RiPanel
Rittal Therm|Rittal_Therm
Siemens TIA Selection Tool|TIA_Selection
Phoenix Contact PROJECT complete|PROJECT_complete
WAGO Smart Designer|Smart_Designer
Weidmuller Configurator|WMC
""")
group("ELE / Design","Power system analysis","Project Network Calculation Study Results Reports Backup",
      "Power-network model, load-flow or short-circuit study records and calculation reports.",
      "Mô hình mạng điện, hồ sơ tính phụ tải/ngắn mạch và báo cáo tính toán.", """
DIgSILENT PowerFactory|PowerFactory
Siemens PSS SINCAL|PSS_SINCAL
SKM PowerTools|SKM_PowerTools
EasyPower|EasyPower
CYME|CYME
OpenDSS|OpenDSS
""")
group("ELE / Design","PCB / electronics","Project Schematics PCB Library BOM Gerber Backup",
      "Electronic schematic and PCB design project including component libraries, BOM and fabrication outputs.",
      "Dự án sơ đồ mạch và PCB, thư viện linh kiện, BOM và file xuất chế tạo.", """
Altium Designer|Altium
KiCad|KiCad
Cadence OrCAD|OrCAD
Siemens PADS|PADS
Autodesk EAGLE|EAGLE
EasyEDA|EasyEDA
CircuitMaker|CircuitMaker
""")

# PLC/PAC and industrial control, including common legacy tools.
group("PROG / PLC","PLC / PAC","Project Library Hardware_Config IO_Map Tests Backup",
      "PLC/PAC engineering project, reusable blocks, hardware configuration, signal map and tested backups.",
      "Dự án PLC/PAC, thư viện block, cấu hình phần cứng, ánh xạ I/O, kiểm thử và sao lưu.", """
Siemens SIMATIC STEP 7 Classic|STEP7_Classic
Siemens STEP 7 Micro/WIN|MicroWIN
Siemens STEP 7 Micro/WIN SMART|MicroWIN_SMART
Siemens LOGO! Soft Comfort|LOGO_Soft
Rockwell RSLogix 500|RSLogix500
Rockwell RSLogix 5|RSLogix5
Rockwell RSLogix 5000|RSLogix5000
Rockwell Connected Components Workbench|CCW
Rockwell FactoryTalk Design Studio|FT_Design_Studio
Mitsubishi GX Developer|GX_Developer
Mitsubishi MELSOFT iQ Works|iQ_Works
Mitsubishi GX IEC Developer|GX_IEC
Omron CX-Programmer|CX_Programmer
Omron CX-One|CX_One
Schneider EcoStruxure Machine Expert|Machine_Expert
Schneider EcoStruxure Machine Expert Basic|Machine_Expert_Basic
Schneider EcoStruxure Control Expert|Control_Expert
Schneider Zelio Soft 2|Zelio_Soft2
Schneider TwidoSuite|TwidoSuite
Schneider Unity Pro|Unity_Pro
Schneider SoMachine|SoMachine
Delta WPLSoft|WPLSoft
Delta ISPSoft|ISPSoft
Delta DIADesigner|DIADesigner
Panasonic Control FPWIN Pro|FPWIN_Pro
Panasonic FPWIN GR|FPWIN_GR
Keyence KV STUDIO|KV_Studio
LS KGLWIN|KGLWIN
LS GMWIN|GMWIN
Inovance InoProShop|InoProShop
B&R Automation Studio|BR_Automation_Studio
Phoenix Contact PLCnext Engineer|PLCnext_Engineer
Phoenix Contact PC Worx|PC_Worx
WAGO e!COCKPIT|eCOCKPIT
WAGO-I/O-PRO|WAGO_IO_PRO
ABB Automation Builder|Automation_Builder
ABB Control Builder Plus|Control_Builder_Plus
Emerson PAC Machine Edition|PAC_Machine_Edition
GE Proficy Machine Edition|Proficy_Machine_Edition
Unitronics UniLogic|UniLogic
Unitronics VisiLogic|VisiLogic
FATEK WinProLadder|WinProLadder
HaiwellHappy|HaiwellHappy
KincoBuilder|KincoBuilder
XINJE XDPPro|XDPPro
XINJE XCPPro|XCPPro
Horner Cscape|Cscape
IDEC WindLDR|WindLDR
Eaton easySoft|easySoft
Eaton XSoft-CODESYS|XSoft_CODESYS
ifm CODESYS|ifm_CODESYS
Lenze PLC Designer|PLC_Designer
Kollmorgen Automation Suite|KAS
Yaskawa MotionWorks IEC|MotionWorks_IEC
Hitachi Control Editor|Control_Editor
Yokogawa FA-M3 WideField3|WideField3
Fuji Electric MICREX-SX Standard Loader|MICREX_SX
ICP DAS ISaGRAF|ISaGRAF
Beremiz|Beremiz
OpenPLC Editor|OpenPLC
Eclipse 4diac IDE|4diac
KEBA KeStudio|KeStudio
""")
group("PROG / PLC","Motion / drive","Project Parameters Motor_Data Tune_Traces IO_Network Backup",
      "Servo, motion and variable-frequency drive configuration, motor parameters, tuning records and backups.",
      "Cấu hình servo, motion, biến tần, tham số động cơ, hồ sơ tuning và bản sao lưu.", """
Siemens SINAMICS Startdrive|Startdrive
Siemens STARTER|STARTER
Siemens SIMOTION SCOUT|SCOUT
Siemens Drive ES|Drive_ES
ABB Drive Composer|Drive_Composer
ABB DriveWindow|DriveWindow
ABB DriveStudio|DriveStudio
Schneider SoMove|SoMove
Schneider Lexium CT|Lexium_CT
Mitsubishi MR Configurator2|MR_Configurator2
Mitsubishi FR Configurator2|FR_Configurator2
Mitsubishi MT Developer2|MT_Developer2
Mitsubishi MR Configurator|MR_Configurator
Yaskawa SigmaWin+|SigmaWin
Yaskawa DriveWizard|DriveWizard
Danfoss VLT Motion Control Tool MCT 10|MCT10
SEW MOVISUITE|MOVISUITE
SEW MOVITOOLS MotionStudio|MOVITOOLS
Lenze EASY Starter|EASY_Starter
Lenze Engineer|Lenze_Engineer
Bosch Rexroth IndraWorks|IndraWorks
Bosch Rexroth ctrlX DRIVE Engineering|ctrlX_Drive
Omron CX-Drive|CX_Drive
Omron CX-Motion|CX_Motion
Rockwell DriveExecutive|DriveExecutive
Rockwell DriveTools SP|DriveTools_SP
Rockwell Motion Analyzer|Motion_Analyzer
Delta ASDA-Soft|ASDA_Soft
Delta VFDSoft|VFDSoft
Delta DIAStudio|DIAStudio
Inovance InoDriveShop|InoDriveShop
LS DriveView 9|DriveView
LS XG-PM|XG_PM
Fuji Electric FRENIC Loader|FRENIC_Loader
Hitachi ProDriveNext|ProDriveNext
KEB COMBIVIS 6|COMBIVIS
Parker DSE Lite|DSE_Lite
Parker ServoManager|ServoManager
Kollmorgen WorkBench|Kollmorgen_WorkBench
Panasonic PANATERM|PANATERM
Oriental Motor MEXE02|MEXE02
Festo Automation Suite|Festo_Automation
Festo Configuration Tool|FCT
HIWIN Thunder|HIWIN_Thunder
IAI SEL PC Software|IAI_SEL
IAI RC PC Software|IAI_RC
Beckhoff TwinCAT Drive Manager|Drive_Manager
SMC ACT Controller Setting Software|ACT_Setting
""")
group("PROG / PLC","Safety configuration","Project Safety_Functions IO_Map Device_Config Validation Backup",
      "Safety controller configuration records, safety I/O mapping and validation evidence. Review and approve using the required safety process.",
      "Cấu hình bộ điều khiển an toàn, ánh xạ I/O safety và hồ sơ xác nhận; phải kiểm tra/phê duyệt theo quy trình an toàn.", """
SICK Safety Designer|Safety_Designer
SICK Flexi Soft Designer|Flexi_Soft
Pilz PNOZmulti Configurator|PNOZmulti
Pilz PAS4000|PAS4000
ABB Pluto Manager|Pluto_Manager
Omron G9SP Configurator|G9SP
Schneider SoSafe Configurable|SoSafe
Banner Safety Controller Software|Banner_Safety
ReeR Mosaic Safety Designer|Mosaic_Designer
Wieland samos PLAN6|samos_PLAN6
Phoenix Contact SAFECONF|SAFECONF
Keyence GC Configurator|GC_Config
""")
group("PROG / PLC","CNC / machine control","Project NC_Programs Machine_Config Parameters Tools Backup",
      "CNC or machine-control engineering files, machine data, NC programs, tooling and backups.",
      "Hồ sơ điều khiển CNC/máy, dữ liệu máy, chương trình NC, dụng cụ và sao lưu.", """
Siemens SINUMERIK Operate|SINUMERIK_Operate
Siemens SinuTrain|SinuTrain
Siemens Run MyVirtual Machine|Run_MyVirtual_Machine
FANUC CNC Guide|CNC_Guide
FANUC LADDER-III|LADDER_III
FANUC SERVO GUIDE|SERVO_GUIDE
Heidenhain TNC Programming Station|TNC_Station
Mitsubishi NC Configurator2|NC_Configurator2
LinuxCNC|LinuxCNC
Mach4|Mach4
""")

# HMI and panel engineering.
group("PROG / HMI","Panel HMI","Project Screens Tags Alarms Assets Backup",
      "HMI panel project, screen objects, tags, alarm configuration, assets and backups.",
      "Dự án HMI, màn hình, tag, cảnh báo, tài nguyên và sao lưu.", """
Siemens WinCC Unified|WinCC_Unified
Siemens WinCC flexible|WinCC_flexible
Siemens ProTool|ProTool
Rockwell FactoryTalk View ME|FT_View_ME
Rockwell PanelBuilder32|PanelBuilder32
Omron CX-Designer|CX_Designer
Omron NB-Designer|NB_Designer
Omron Sysmac Studio HMI|Sysmac_HMI
Schneider Vijeo Designer|Vijeo_Designer
Schneider EcoStruxure Operator Terminal Expert|OTE
Pro-face BLUE|Proface_BLUE
Pro-face GP-PRO/PBIII|GP_PRO_PBIII
Weintek EasyBuilder 8000|EB8000
Mitsubishi GT Designer3|GT_Designer3
Mitsubishi GT Designer2|GT_Designer2
Delta DOPSoft|DOPSoft
Delta DIAScreen|DIAScreen
Delta Screen Editor|Screen_Editor
Inovance InoTouchPAD|InoTouchPAD
LS XP-Builder|XP_Builder
Kinco DTools|DTools
Kinco HMIware|HMIware
Keyence VT STUDIO|VT_Studio
Panasonic Terminal GTWIN|GTWIN
Fuji Electric V-SFT|V_SFT
Hakko V-SFT|Hakko_VSFT
Maple Systems EBPro|EBPro
Red Lion Crimson|Crimson
Beijer iX Developer|iX_Developer
Eaton Galileo|Galileo
Eaton Visual Designer|Visual_Designer
Horner Cscape|Cscape
Unitronics UniLogic|UniLogic
FATEK FvDesigner|FvDesigner
Haiwell Cloud HMI|Haiwell_HMI
""")
group("PROG / HMI","Web / PC HMI","Project Screens Tags Assets Configuration Deployment Backup",
      "Web or PC HMI source, screen/tag configuration, assets and deployment package.",
      "Mã nguồn HMI web/PC, cấu hình màn hình/tag, tài nguyên và gói triển khai.", """
CODESYS Visualization|CODESYS_Visu
Beckhoff TwinCAT HMI|TwinCAT_HMI
B&R mapp View|mapp_View
Pilz PASvisu|PASvisu
Inductive Automation Ignition Perspective|Ignition_Perspective
Qt for Python|Qt_Python
AdvancedHMI|AdvancedHMI
Node-RED Dashboard|NodeRED_Dashboard
""")

# Robot programming and OLP (different destination from simulation is intentional).
group("PROG / Robot","Robot programming","Project Programs Controller_Backup Tool_Frames IO_Config Tests",
      "Robot controller source, native project, backups, tool/base data, interface mapping and commissioning tests.",
      "Mã nguồn điều khiển robot, project gốc, backup, tool/base, giao diện I/O và hồ sơ kiểm thử.", """
Yaskawa MotoPlus SDK|MotoPlus
Kawasaki KIDE|KIDE
Stäubli Robotics Suite|Staubli_SRS
Epson RC+|Epson_RC_Plus
DENSO WINCAPS III|WINCAPS_III
DENSO ORiN2 SDK|ORiN2
Mitsubishi RT ToolBox3|RT_ToolBox3
Mitsubishi RT ToolBox2|RT_ToolBox2
OMRON ACE|Omron_ACE
Universal Robots PolyScope|PolyScope
Universal Robots URCap SDK|URCap_SDK
Techman TMflow|TMflow
DobotStudio Pro|DobotStudio_Pro
DobotStudio|DobotStudio
Doosan DART Studio|DART_Studio
Hanwha Robotics RODI|RODI
Neuromeka IndyFramework|IndyFramework
UFACTORY xArm Studio|xArm_Studio
Hans Robot Elfin Studio|Elfin_Studio
AUBO Scope|AUBO_Scope
JAKA Zu App|JAKA_Zu
""")
group("PROG / Robot","Offline programming","Project Cell_Models Programs Tool_Frames Postprocessors Export Backup",
      "Offline robot programming project, tools/frames, cell models, postprocessors and exported programs.",
      "Dự án lập trình robot offline, tool/frame, mô hình cell, postprocessor và chương trình xuất.", """
RoboDK|RoboDK
Siemens Process Simulate|Process_Simulate
Dassault DELMIA|DELMIA
Delfoi Robotics|Delfoi_Robotics
ArtiMinds RPS|ArtiMinds_RPS
Octopuz|Octopuz
Robotmaster|Robotmaster
SprutCAM X Robot|SprutCAM_Robot
MoveIt|MoveIt
ROS 2|ROS2
""")

# Industrial SCADA, DCS, connectivity and factory data.
group("PROG / SCADA","SCADA","Project Screens Tags Alarms Historian Reports Backup",
      "SCADA project with visualization, tags, alarms, historian/report configuration and backed-up source.",
      "Dự án SCADA, giao diện, tag, cảnh báo, historian/báo cáo và sao lưu mã nguồn.", """
Siemens WinCC Unified|WinCC_Unified
Siemens WinCC Open Architecture|WinCC_OA
Rockwell FactoryTalk View SE|FT_View_SE
Rockwell FactoryTalk Optix|FT_Optix
AVEVA InTouch HMI|InTouch
AVEVA Plant SCADA|Plant_SCADA
AVEVA Edge|AVEVA_Edge
Citect SCADA|Citect
GE Vernova CIMPLICITY|CIMPLICITY
GE Vernova iFIX|iFIX
Schneider EcoStruxure Geo SCADA Expert|Geo_SCADA
Schneider EcoStruxure Power Operation|Power_Operation
COPA-DATA zenon|zenon
ICONICS GENESIS64|GENESIS64
Inductive Automation Ignition Edge|Ignition_Edge
Mitsubishi MC Works64|MC_Works64
Omron CX-Supervisor|CX_Supervisor
Emerson Movicon.NExT|Movicon_Next
Beckhoff TwinCAT HMI|TwinCAT_HMI
B&R APROL|APROL
Delta DIAView|DIAView
LS InfoU|InfoU
Advantech WebAccess/SCADA|WebAccess
Softing dataFEED OPC Suite|dataFEED
WinTr SCADA|WinTr
VTScada|VTScada
PcVue|PcVue
PROMOTIC|PROMOTIC
Rapid SCADA|Rapid_SCADA
ScadaBR|ScadaBR
FUXA|FUXA
OpenSCADA|OpenSCADA
""")
group("PROG / SCADA","DCS / process control","Project Control_Modules Graphics IO_Config Alarms Tests Backup",
      "Distributed/process control engineering, control modules, I/O and operator graphics with validated backups.",
      "Hồ sơ điều khiển phân tán/quá trình, module điều khiển, I/O, đồ họa vận hành và backup đã kiểm tra.", """
Siemens SIMATIC PCS 7|PCS7
Siemens SIMATIC PCS neo|PCS_neo
ABB System 800xA|System_800xA
ABB Freelance|Freelance
Emerson DeltaV|DeltaV
Honeywell Experion PKS|Experion_PKS
Yokogawa CENTUM VP|CENTUM_VP
Yokogawa STARDOM|STARDOM
Schneider EcoStruxure Foxboro DCS|Foxboro_DCS
Rockwell PlantPAx|PlantPAx
Valmet DNA|Valmet_DNA
Azbil Harmonas-DEO|Harmonas_DEO
""")
group("PROG / SCADA","Network / OPC / IIoT","Project Device_Config Network Tags Certificates Tests Backup",
      "Industrial communication and edge configuration, device/network inventory, tag mapping, test records and reference certificate information. Do not archive secrets in shared folders.",
      "Cấu hình truyền thông/edge, danh mục mạng và thiết bị, mapping tag, kiểm thử và tham chiếu chứng thư. Không lưu bí mật trong thư mục chung.", """
PTC KEPServerEX|KEPServerEX
Kepware ThingWorx Industrial Connectivity|ThingWorx_IC
Matrikon OPC Server|Matrikon_OPC
Softing OPC UA SDK|Softing_OPC_UA
Unified Automation UaExpert|UaExpert
Prosys OPC UA Browser|Prosys_UA_Browser
Siemens Industrial Edge|Industrial_Edge
Siemens PRONETA|PRONETA
Siemens Primary Setup Tool|Primary_Setup
Siemens SINEC NMS|SINEC_NMS
Rockwell RSLinx Classic|RSLinx
Rockwell FactoryTalk Linx|FT_Linx
Rockwell BOOTP-DHCP Tool|BOOTP_DHCP
HMS Anybus Configuration Manager|Anybus_CM
ProSoft Configuration Builder|PCB_ProSoft
Hirschmann HiDiscovery|HiDiscovery
Hirschmann Industrial HiVision|HiVision
Moxa MXview One|MXview
Moxa Device Search Utility|Moxa_DSU
Phoenix Contact FL Network Manager|FL_Network
Turck Service Tool|Turck_Service
ifm moneo configure|moneo_configure
Balluff Engineering Tool|BET
SICK SOPAS ET|SOPAS_ET
IO-Link Device Tool|IO_Link_Tool
Wireshark|Wireshark
MQTT Explorer|MQTT_Explorer
HMS Ewon eBuddy|eBuddy
Modbus Poll|Modbus_Poll
Modbus Slave|Modbus_Slave
QModMaster|QModMaster
Simply Modbus|Simply_Modbus
Node-RED|Node_RED
Eclipse Mosquitto|Mosquitto
EMQX|EMQX
HiveMQ|HiveMQ
ThingsBoard|ThingsBoard
PTC ThingWorx|ThingWorx
""")
group("PROG / SCADA","MES / data / historian","Project Interfaces Tags Data_Model Dashboards Reports Deployment Backup",
      "MES, historian, OEE or industrial analytics configuration, interfaces, data model, reports and deployment records.",
      "Cấu hình MES, historian, OEE/phân tích dữ liệu công nghiệp, giao diện, mô hình dữ liệu, báo cáo và triển khai.", """
AVEVA PI System|PI_System
AVEVA Historian|AVEVA_Historian
GE Proficy Historian|Proficy_Historian
Siemens Opcenter|Opcenter
Rockwell FactoryTalk ProductionCentre|ProductionCentre
Dassault DELMIA Apriso|Apriso
SAP Digital Manufacturing|SAP_DM
Sepasoft MES Modules|Sepasoft_MES
Tulip|Tulip
Grafana|Grafana
InfluxDB|InfluxDB
TimescaleDB|TimescaleDB
Microsoft SQL Server|SQL_Server
PostgreSQL|PostgreSQL
""")

# Vision, image processing, readers and metrology.
group("PROG / Vision","Vision engineering","Project Jobs Images Calibration Recipes Tests Backup",
      "Vision inspection job, representative images, calibration, recipes, tests and native configuration backups.",
      "Job kiểm tra vision, ảnh mẫu, hiệu chuẩn, recipe, kiểm thử và sao lưu cấu hình gốc.", """
Cognex In-Sight Vision Suite|InSight_Vision_Suite
Cognex VisionPro|VisionPro
Cognex VisionPro Deep Learning|VisionPro_DL
Cognex VisionPro ViDi|ViDi
Keyence XG VisionEditor|XG_VisionEditor
Keyence CV-X Simulator|CVX_Simulator
Keyence IV Navigator|IV_Navigator
Keyence VS Creator|VS_Creator
Keyence LJ Navigator|LJ_Navigator
Omron FH/FHV Vision System Software|FH_FHV
Omron AutoVISION|AutoVISION
SICK AppStudio|AppStudio
Zebra Aurora Vision Studio|Aurora_Vision
Zebra Aurora Design Assistant|Aurora_DA
Matrox Imaging Library|MIL
Datalogic IMPACT|IMPACT
MVTec MERLIC|MERLIC
MVTec Deep Learning Tool|Deep_Learning_Tool
NI Vision Builder AI|Vision_Builder_AI
NI Vision Development Module|Vision_Dev_Module
Basler pylon|pylon
Teledyne DALSA Sherlock|Sherlock
Teledyne DALSA Sapera LT|Sapera_LT
Teledyne FLIR Spinnaker SDK|Spinnaker
Allied Vision Vimba X|Vimba_X
IDS peak|IDS_peak
Balluff BVS Cockpit|BVS_Cockpit
HIKROBOT VisionMaster|VisionMaster
HIKROBOT MVS|MVS
Dahua Machine Vision SDK|Dahua_MV
LMI Gocator|Gocator
Photoneo PhoXi Control|PhoXi_Control
Mech-Mind Mech-Vision|Mech_Vision
Mech-Mind Mech-Viz|Mech_Viz
Zivid Studio|Zivid_Studio
OpenCV|OpenCV
MATLAB Image Processing Toolbox|MATLAB_Image
""")
group("PROG / Vision","Barcode / identification","Project Reader_Config Recipes Codes Samples Tests Backup",
      "Barcode, RFID or identification-reader configuration, trigger/handshake mapping, sample codes and tests.",
      "Cấu hình đầu đọc barcode/RFID, tín hiệu trigger/handshake, mã mẫu và hồ sơ kiểm thử.", """
Keyence AutoID Network Navigator|AutoID_Navigator
SICK SOPAS ET|SOPAS_ET
Datalogic DL.CODE|DL_CODE
Datalogic Aladdin|Aladdin
Zebra 123Scan|Zebra_123Scan
Zebra RFID SDK|Zebra_RFID
Balluff BIS Cockpit|BIS_Cockpit
Omron RFID System Tool|Omron_RFID
""")

# AGVs / AMRs and fleet engineering.
group("PROG / AGV-AMR","Fleet management","Project Maps Routes Missions Interface Logs Backup",
      "Fleet project and configuration snapshots, maps, routes, missions, interface contracts and test logs.",
      "Dự án/cấu hình quản lý đội xe, bản đồ, tuyến, nhiệm vụ, giao diện và nhật ký kiểm thử.", """
OMRON FLOW Core|FLOW_Core
OMRON MobilePlanner|MobilePlanner
Seegrid Supervisor|Seegrid_Supervisor
Geekplus Fleet Management System|Geekplus_FMS
HIKROBOT RCS|HIK_RCS
ForwardX f(x) Fleet Manager|ForwardX_Fleet
SEER Robotics Roboshop|Roboshop
SEER Robotics RDS|SEER_RDS
BlueBotics ANT lab|ANT_lab
BlueBotics ANT server|ANT_server
Open-RMF|Open_RMF
""")
group("PROG / AGV-AMR","Navigation / robotics middleware","Project Maps Localization Navigation Interface Tests Backup",
      "Navigation or robotics middleware source, maps, localization configuration and integration tests.",
      "Mã nguồn điều hướng/middleware robot, bản đồ, cấu hình định vị và thử tích hợp.", """
ROS 2|ROS2
Nav2|Nav2
SLAM Toolbox|SLAM_Toolbox
Cartographer|Cartographer
RTAB-Map|RTAB_Map
Open-RMF Traffic Editor|RMF_Traffic_Editor
""")

# Stable classification for the original 93 presets, without modifying any records.
BASE_KINDS = {
    "SIM":"Factory simulation",
    "LAYOUT / 2D":"2D CAD",
    "LAYOUT / 3D":"Factory / facility design",
    "MEC / 3D":"3D CAD",
    "MEC / 2D":"2D CAD",
    "MEC / Fluid Power":"Fluid power",
    "ELE / Design":"Electrical CAD",
    "PROG / PLC":"PLC / PAC",
    "PROG / HMI":"Panel HMI",
    "PROG / Robot":"Robot programming",
    "PROG / SCADA":"SCADA",
    "PROG / Vision":"Vision engineering",
    "PROG / AGV-AMR":"Fleet management",
}
BASE_OVERRIDE = {
    ("SIM",name):"Robot simulation" for name in (
        "ABB_RobotStudio","FANUC_ROBOGUIDE","KUKA_Sim","KUKA_OfficeLite",
        "Yaskawa_MotoSim","RoboDK","Kawasaki_K_ROSET","Universal_Robots_URSim","Siemens_Process_Simulate","Dassault_DELMIA")
}
BASE_OVERRIDE.update({("SIM",name):"Virtual commissioning" for name in (
    "Factory_IO","RF_Suite","TwinCAT_Simulation","Siemens_SIMIT")})
BASE_OVERRIDE[("PROG / Vision","DataMan")]="Barcode / identification"
KIND_LABELS = {
    "Robot simulation":"Mô phỏng robot", "Factory simulation":"Mô phỏng nhà máy",
    "Virtual commissioning":"Chạy thử ảo", "FEA / CFD / multiphysics":"FEA / CFD / đa vật lý",
    "Circuit simulation":"Mô phỏng mạch", "2D CAD":"CAD 2D", "Factory / facility design":"Layout nhà máy",
    "3D CAD":"CAD 3D", "CAM / tooling":"CAM / dụng cụ", "Fluid power":"Khí nén / thủy lực",
    "Electrical CAD":"CAD điện", "Panel / device selection":"Chọn tủ / thiết bị",
    "Power system analysis":"Phân tích hệ điện", "PCB / electronics":"PCB / điện tử",
    "PLC / PAC":"PLC / PAC", "Motion / drive":"Servo / biến tần", "Safety configuration":"Cấu hình safety",
    "CNC / machine control":"CNC / điều khiển máy", "Panel HMI":"HMI màn hình",
    "Web / PC HMI":"HMI web / PC", "Robot programming":"Lập trình robot", "Offline programming":"Lập trình offline",
    "SCADA":"SCADA", "DCS / process control":"DCS / quá trình", "Network / OPC / IIoT":"Mạng / OPC / IIoT",
    "MES / data / historian":"MES / dữ liệu / historian", "Vision engineering":"Xử lý ảnh / vision",
    "Barcode / identification":"Barcode / RFID", "Fleet management":"Quản lý đội xe",
    "Navigation / robotics middleware":"Điều hướng / middleware", "Custom / other":"Khác / tùy chỉnh",
}
DESCRIPTIONS_VI = {g.description:g.vi for g in GROUPS}
KIND_BY_KEY = {(g.target,folder.casefold()):g.kind for g in GROUPS for _,folder in g.entries}
KIND_BY_KEY.update({(target,folder.casefold()):kind for (target,folder),kind in BASE_OVERRIDE.items()})

def tool_kind(template):
    """Lookup UI-only classification, including renamed custom entries."""
    return KIND_BY_KEY.get(template.key,BASE_KINDS.get(template.target,"Custom / other"))

def rows():
    for g in GROUPS:
        for name,folder in g.entries:
            yield g.target,name,folder,g.paths,g.description
