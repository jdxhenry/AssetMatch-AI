# AssetMatch-AI
AssetMatch AI Intelligent IT Asset Reconciliation and Duplicate Detection

Final project for the Building AI course — Elements of AI

Author: David Xavier Henry J
Project status: Planned / initial design
Summary
AssetMatch AI helps IT teams identify duplicate and inconsistent asset records across inventory and CMDB platforms. It combines text similarity and machine learning to recommend potential matches for human review, improving inventory quality and reconciliation.
Background
Organizations often use multiple IT asset discovery and management platforms, such as Lansweeper, Microsoft Configuration Manager (SCCM), Snow License Manager, Flexera and ServiceNow CMDB. The same physical device may appear differently in each system because of naming conventions, incomplete identifiers, outdated inventory or inconsistent data collection.

The project aims to address:
- Duplicate asset records across inventory sources.
- Inconsistent hostnames, manufacturer names and device model descriptions.
- Missing or conflicting serial numbers and other identifiers.
- Manual effort spent comparing inventory exports and investigating discrepancies.
- Unreliable asset counts that can affect reporting, lifecycle planning and software license reconciliation.
These problems can recur whenever organizations import inventory, integrate new discovery sources, migrate platforms or perform periodic reconciliation. Their frequency varies with the environment and data quality; this project does not assume a universal duplicate rate.

My motivation comes from my professional experience in IT Asset Management, Software Asset Management, inventory discovery and enterprise tool integrations. I want to explore how the AI techniques learned in the Building AI course can reduce repetitive reconciliation work while preserving human control over asset records.
How is it used?
AssetMatch AI is intended for ITAM analysts, CMDB administrators, discovery engineers, SAM specialists and IT operations teams. It could be used during periodic inventory reviews, system migrations, audit preparation or investigation of conflicting records.
Proposed workflow
```mermaid
flowchart TD
    A[Upload inventory CSV files] --> B[Validate and normalize records]
    B --> C[Generate candidate record pairs]
    C --> D[Extract similarity features]
    D --> E[Score potential matches]
    E --> F[Human review]
    F --> G[Export reconciliation report]
    F --> H[Collect reviewed labels for future training]
```
1. Upload inventory exports from two or more sources.
2. Validate fields and normalize asset identifiers and descriptions.
3. Identify plausible candidate matches using identifiers and nearest-neighbor search.
4. Calculate similarity features and estimate whether each pair represents the same asset.
5. Present likely matches, uncertain cases and conflicting identifiers for review.
6. Allow analysts to confirm or reject recommendations and export a reconciliation report.
Illustrative example
Field	Lansweeper record	CMDB record
Hostname	DELL-LAT-5420-001	dell_lat5420_001
Manufacturer	Dell Inc.	Dell
Model	Latitude 5420	Dell Latitude 5420
Serial number	DEMO123	DEMO123
Operating system	Windows 11 Pro	Microsoft Windows 11 Pro
These fictional records are plausible matches despite differences in naming. The proposed system would display the matching serial number and similar descriptions as evidence, rather than automatically merging the records.

ITAM teams need accurate recommendations, CMDB owners need traceability, and security and privacy teams need controlled handling of inventory information. The initial solution will be read-only with respect to source systems. No asset will be automatically deleted or merged.
Data sources and AI methods
Data sources
The initial prototype will use locally generated synthetic CSV datasets representing inventory exports. No confidential employer data or production credentials will be included in the public repository.

Planned fields include source record ID, hostname, serial number, manufacturer, model, operating system, device type and last discovery date. MAC addresses or other identifiers may be included only as synthetic values where useful.

The dataset will contain known matching and non-matching records, including formatting differences, missing values, stale records, conflicting identifiers and similar devices that are actually distinct. A synthetic ground-truth asset ID will be used to generate evaluation labels, but will never be supplied to the model as an input feature.
AI techniques
Technique	Proposed application
Bag of words	Represent textual asset descriptions as numerical features.
TF-IDF	Give informative words and character sequences greater weight.
Cosine similarity and vector distances	Compare normalized asset descriptions.
Nearest neighbors	Retrieve plausible matching records without comparing every possible pair.
Logistic regression	Estimate the probability that a candidate pair represents the same asset using labelled examples.
Training and test data	Evaluate performance on unseen assets and reduce the risk of overfitting.
Deterministic checks, such as exact serial-number matching and conflicting identifier detection, will complement the AI methods. Missing values will not be treated as evidence of a match. Conflicting reliable identifiers will be flagged for review.
Model evaluation
The planned evaluation will compare a simple exact-identifier baseline against the similarity-based and logistic regression approaches. Data will be split by underlying asset identity before generating training and test pairs, so records belonging to the same asset do not leak between sets. TF-IDF and model parameters will be fitted using training data only; decision thresholds will be selected on validation data.

Evaluation will include precision, recall, F1 score, a confusion matrix and candidate retrieval recall. False matches are particularly important because incorrectly combining two different assets can damage inventory integrity. No measured accuracy is available yet.
Planned technology stack
Component	Technology
Programming	Python
Data processing	pandas, NumPy
Machine learning	scikit-learn
User interface	Streamlit
Input and output	CSV
Testing	pytest
Version control	Git and GitHub
The prototype is designed to run locally on a CPU without paid AI APIs or a dedicated GPU.
Challenges
- Synthetic data cannot establish real-world accuracy or represent every enterprise inventory inconsistency.
- Missing, reused or incorrectly recorded serial numbers can make reliable matching difficult.
- Similar hostnames and hardware models do not necessarily identify the same device.
- Virtual machines, cloned systems and hardware replacements may require different reconciliation rules.
- Pairwise similarity is not necessarily transitive; grouping records into a single asset requires additional consistency checks.
- Large inventories require efficient candidate retrieval and performance testing.
- Model scores may not be well calibrated and must not be treated as guarantees of identity.
- Inventory data may contain sensitive infrastructure or personal information. Production deployment requires appropriate access controls, data minimization and retention policies.
AssetMatch AI will recommend potential matches, not establish software license compliance, determine contractual entitlements or replace an authoritative CMDB. Human review remains essential, particularly for uncertain or conflicting records.
What next?
The project will be developed in stages:
- [ ] Define the common inventory schema and generate labelled synthetic datasets.
- [ ] Implement CSV validation and data normalization.
- [ ] Build the exact-match baseline and TF-IDF nearest-neighbor candidate retrieval.
- [ ] Train and evaluate a logistic regression matching model.
- [ ] Build a Streamlit interface for match review and evidence display.
- [ ] Add CSV reconciliation exports, automated tests and reproducible evaluation documentation.
- [ ] Publish demonstration screenshots and setup instructions.
Future enhancements could include authorized integrations with enterprise inventory platforms, incremental reconciliation, analyst feedback, duplicate clustering, scalable indexing and audit history. Validation with appropriately authorized and anonymized real-world data would be necessary before enterprise deployment.

Further development would benefit from collaboration with ITAM and CMDB specialists, machine learning engineers and security teams to validate matching rules, evaluation design and operational safeguards.
Acknowledgments
- Building AI — Elements of AI, created by the University of Helsinki and Reaktor, for the course concepts and final project README template.
- Professional ITAM, SAM and CMDB reconciliation workflows for the project inspiration.
- scikit-learn, BSD-3-Clause; pandas, BSD-3-Clause; NumPy, BSD-3-Clause; and Streamlit, Apache-2.0, are planned open-source dependencies. Their contributors are acknowledged; dependencies have not yet been integrated.
AssetMatch AI is an independent educational project and is not affiliated with or endorsed by any of the enterprise software vendors mentioned above. No third-party datasets, code or images have been incorporated into the initial project design.
