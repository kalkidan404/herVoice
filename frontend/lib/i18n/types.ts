export type Locale = "en" | "am" | "om" | "ti" | "so" | "aa";

export interface LocaleMeta {
  code: Locale;
  nativeName: string;
  englishName: string;
  script: "Latin" | "Ethiopic";
}

export const SUPPORTED_LOCALES: LocaleMeta[] = [
  { code: "en", nativeName: "English", englishName: "English", script: "Latin" },
  { code: "am", nativeName: "አማርኛ", englishName: "Amharic", script: "Ethiopic" },
  { code: "om", nativeName: "Afaan Oromo", englishName: "Afaan Oromo", script: "Latin" },
  { code: "ti", nativeName: "ትግርኛ", englishName: "Tigrinya", script: "Ethiopic" },
  { code: "so", nativeName: "Af-Soomaali", englishName: "Somali", script: "Latin" },
  { code: "aa", nativeName: "Qafar af", englishName: "Afar", script: "Latin" },
];

export interface TranslationDict {
  nav: {
    learn: string;
    scenarios: string;
    safety: string;
    support: string;
    assistant: string;
    capture: string;
    report: string;
    login: string;
    register: string;
    dashboard: string;
    settings: string;
    logout: string;
    quickExit: string;
    languageLabel: string;
  };
  home: {
    badge: string;
    headline: string;
    subheadline: string;
    primaryGetSupport: string;
    primaryCapture: string;
    primaryLearn: string;
    cardLearnTitle: string;
    cardLearnDesc: string;
    cardScenariosTitle: string;
    cardScenariosDesc: string;
    cardSafetyTitle: string;
    cardSafetyDesc: string;
    cardAssistantTitle: string;
    cardAssistantDesc: string;
    privacyNote: string;
  };
  auth: {
    loginTitle: string;
    loginSubtitle: string;
    emailLabel: string;
    passwordLabel: string;
    showPassword: string;
    hidePassword: string;
    forgotPassword: string;
    loginButton: string;
    signingIn: string;
    noAccount: string;
    createAccountLink: string;
    registerTitle: string;
    registerSubtitle: string;
    fullNameLabel: string;
    confirmPasswordLabel: string;
    agreeTermsPrefix: string;
    termsLink: string;
    createAccountButton: string;
    creatingAccount: string;
    haveAccount: string;
    signInLink: string;
    mfaTitle: string;
    mfaSubtitle: string;
    mfaCodeLabel: string;
    verifyAndSignIn: string;
    forgotTitle: string;
    forgotSubtitle: string;
    requestResetButton: string;
    backToLogin: string;
    resetTitle: string;
    resetButton: string;
    verifyEmailTitle: string;
    verifyEmailButton: string;
    resendButton: string;
    errInvalidEmail: string;
    errPasswordLength: string;
    errPasswordMismatch: string;
    errAcceptTerms: string;
  };
  capture: {
    title: string;
    subtitle: string;
    takeScreenshot: string;
    previewTitle: string;
    saveEvidence: string;
    saving: string;
    cancel: string;
    savedBanner: string;
    viewDetails: string;
    moreOptionsTitle: string;
    vaultTitle: string;
    vaultSubtitle: string;
    searchPlaceholder: string;
    emptyVault: string;
    openDetails: string;
    downloadOriginal: string;
    checkIntegrity: string;
    technicalDetails: string;
    quickExitNote: string;
  };
  assistant: {
    title: string;
    subtitle: string;
    disclaimer: string;
    placeholder: string;
    send: string;
    thinking: string;
    retry: string;
    emptyPrompt: string;
  };
  support: {
    title: string;
    subtitle: string;
    emergencyTitle: string;
    emergencyBody: string;
  };
  safety: {
    title: string;
    subtitle: string;
  };
  learn: {
    title: string;
    subtitle: string;
  };
}
