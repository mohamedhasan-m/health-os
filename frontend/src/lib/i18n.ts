export type Lang = "en" | "ta";

export const copy: Record<Lang, Record<string, string>> = {
  en: {
    brand: "HealthOS AI",
    subtitle: "Unified Healthcare Intelligence Ecosystem",
    disclaimer: "Decision-support platform (synthetic demo data). All AI outputs require clinician verification.",
    meditrace: "MediTrace AI",
    ruralcare: "RuralCare AI",
    pharmaguard: "PharmaGuard AI",
    predictcare: "PredictCare AI",
    clinscribe: "ClinScribe AI",
    consent: "Consent & Audit",
    runAnalysis: "Run Analysis",
    lowBandwidth: "Low-Bandwidth Mode",
  },
  ta: {
    brand: "HealthOS AI",
    subtitle: "ஒருங்கிணைந்த மருத்துவ நுண்ணறிவு தளம்",
    disclaimer: "மருத்துவ உதவி தளம் (மாதிரி தரவு). அனைத்து AI முடிவுகளும் மருத்துவர் சரிபார்ப்பிற்குட்பட்டவை.",
    meditrace: "MediTrace AI",
    ruralcare: "RuralCare AI",
    pharmaguard: "PharmaGuard AI",
    predictcare: "PredictCare AI",
    clinscribe: "ClinScribe AI",
    consent: "ஒப்புதல் & தணிக்கை",
    runAnalysis: "பகுப்பாய்வு செய்க",
    lowBandwidth: "குறைந்த இணைய பயன்முறை",
  },
};
