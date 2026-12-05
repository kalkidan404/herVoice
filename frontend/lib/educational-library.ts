export interface TfbgvType {
  slug: string;
  title: string;
  shortSummary: string;
  definition: string;
  example: string;
  warningSigns: string[];
  potentialImpact: string[];
  safetyActions: string[];
  evidenceActions: string[];
  contextNote: string;
  contentWarning?: string;
}

export interface DocumentedCase {
  id: string;
  title: string;
  region: string;
  year: string;
  abuseTypes: string[];
  recordType: "Research Report" | "Documented Investigation" | "Policy & Prevalence Brief";
  summary: string;
  sourceName: string;
  sourceUrl: string;
}

export const UNDERSTANDING_TFGBV = {
  whatItMeans:
    "Technology-facilitated gender-based violence (TFGBV) is any act of violence, harassment, coercion, or abuse committed, assisted, or amplified using digital tools—such as social media, messaging apps, phones, or AI—that targets someone because of their gender or disproportionately harms women and girls.",
  howTechFacilitates:
    "Digital platforms can make abuse faster, anonymous, continuous, and harder to escape. Perpetrators can use fake accounts, location-tracking features, mass-messaging, or manipulated media to reach a person anywhere, at any hour, and across multiple platforms.",
  onlineOfflineLink:
    "Online abuse is not separate from real life. Digital threats frequently escalate into offline stalking, intimidation at home or work, financial coercion, or physical harm—and even when abuse stays online, its psychological and social consequences are very real.",
  whyDisproportionate:
    "Deep-rooted gender inequalities, misogyny, and double standards carry over into digital spaces. Women and girls—especially journalists, activists, students, and women in public life—are frequently targeted with sexualized insults, body-shaming, and threats meant to silence them.",
  impacts: [
    { area: "Personal Safety", detail: "Fear of physical tracking, doxxing, or threats escalating offline." },
    { area: "Privacy", detail: "Loss of control over personal photos, phone numbers, home addresses, or private messages." },
    { area: "Reputation", detail: "Impersonation, defamation, or manipulated media damaging trust with family and community." },
    { area: "Education & Employment", detail: "Harassment campaigns forcing targets to leave school, lose jobs, or step back from public work." },
    { area: "Mental Well-being", detail: "Chronic stress, anxiety, sleep disruption, isolation, and self-censorship." },
  ],
};

export const TFBGV_TYPES: TfbgvType[] = [
  {
    slug: "cyberstalking-and-harassment",
    title: "Cyberstalking & Persistent Online Harassment",
    shortSummary: "Repeated, unwanted monitoring, tracking, or hostile contact across digital spaces.",
    definition:
      "Cyberstalking involves using digital tools to repeatedly monitor, track, or contact someone against their wishes in a way that causes fear, distress, or a sense of being watched.",
    example:
      "Illustrative example: Someone repeatedly messages a woman after she blocks them, creates new accounts to bypass blocks, and comments about places she visited that day.",
    warningSigns: [
      "Messages referencing your offline routine, workplace, or location.",
      "New accounts contacting you immediately after you block an earlier account.",
      "Unexplained login alerts or location-sharing settings turned on without your knowledge.",
    ],
    potentialImpact: [
      "Constant hyper-vigilance and fear for physical safety.",
      "Withdrawal from social media, work, or daily routines.",
    ],
    safetyActions: [
      "Turn off location sharing on social apps and check device permissions.",
      "Enable two-factor authentication (2FA) and review active login sessions.",
      "Reach out to a trusted person or support organization if you feel unsafe.",
    ],
    evidenceActions: [
      "Save unedited screenshots showing usernames, timestamps, and full message context.",
      "Record profile URLs of any new accounts created to bypass blocks.",
    ],
    contextNote:
      "A single polite disagreement or one-off critical comment is not cyberstalking. Patterns of repeated, unwanted contact or surveillance signal abuse.",
  },
  {
    slug: "online-threats-and-intimidation",
    title: "Online Threats & Intimidation",
    shortSummary: "Direct or veiled threats of physical, sexual, or psychological harm.",
    definition:
      "Online threats and intimidation include statements expressing an intent or wish to hurt someone, damage their property, or harm people close to them—including veiled warnings like 'you will regret this.'",
    example:
      "Illustrative example: A user leaves comments saying 'Keep speaking and we will visit your home' under a journalist's public post.",
    warningSigns: [
      "Explicit or coded threats of violence or sexual assault.",
      "Threats mentioning family members, schools, or employers.",
    ],
    potentialImpact: [
      "Immediate safety risks and severe emotional distress.",
      "Self-censorship out of fear of retaliation.",
    ],
    safetyActions: [
      "If you believe you are in immediate physical danger, contact local emergency services (e.g., 991 in Ethiopia) or a trusted person right away.",
      "Do not confront or reply to the threatening account.",
    ],
    evidenceActions: [
      "Capture full-screen screenshots or a continuous screen recording showing the threat, account handle, date, and URL.",
    ],
    contextNote:
      "Harsh criticism of an idea or public policy is protected expression; threats of harm or intimidation targeting a person are not.",
    contentWarning: "Discusses threats of violence and intimidation.",
  },
  {
    slug: "non-consensual-intimate-images",
    title: "Non-Consensual Sharing of Intimate Images",
    shortSummary: "Sharing or threatening to share private intimate photos or videos without consent.",
    definition:
      "Non-consensual intimate image sharing happens when someone distributes, posts, or forwards private sexual or intimate photos or videos of another person without their explicit permission.",
    example:
      "Illustrative example: A former partner shares private photos in a group chat after a breakup to humiliate or punish the person.",
    warningSigns: [
      "Hints or threats that private photos will be posted publicly or sent to family.",
      "Accounts demanding money or compliance to keep images private.",
    ],
    potentialImpact: [
      "Severe emotional trauma, social stigma, and harm to education or employment.",
    ],
    safetyActions: [
      "You are not to blame—even if you originally shared an image in trust, sharing it without consent is abuse.",
      "Report the content immediately to the platform's intimate-image reporting channel.",
      "Seek confidential legal or psychosocial support.",
    ],
    evidenceActions: [
      "Document the URLs, group names, and account handles where the content appeared without re-sharing the intimate images publicly.",
    ],
    contextNote:
      "Consent to take or share an image with one person never equals consent to distribute it to others.",
    contentWarning: "Discusses non-consensual intimate image abuse.",
  },
  {
    slug: "image-based-sexual-abuse-deepfakes",
    title: "Image-Based Sexual Abuse & Manipulated Imagery",
    shortSummary: "AI-altered or synthetic intimate images (deepfakes) created without consent.",
    definition:
      "This includes creating, editing, or distributing sexually explicit or demeaning images or videos—including AI-generated 'deepfakes'—using someone's likeness without their consent.",
    example:
      "Illustrative example: Someone uses an AI editing tool to place a woman's face onto explicit imagery and circulates it to discredit her.",
    warningSigns: [
      "Altered photos or videos circulating without your permission.",
      "Accounts claiming to have 'leaked' media that was fabricated.",
    ],
    potentialImpact: [
      "Reputational harm, harassment, and psychological distress.",
    ],
    safetyActions: [
      "Report manipulated non-consensual imagery under platform synthetic-media and harassment policies.",
      "Lock down public profile photos where possible to reduce unauthorized copying.",
    ],
    evidenceActions: [
      "Save links, timestamps, and account details of who posted or amplified the manipulated media.",
    ],
    contextNote:
      "Even when imagery is synthetic or fake, distributing it without consent causes real-world harm and is a form of abuse.",
    contentWarning: "Discusses manipulated sexual imagery.",
  },
  {
    slug: "sextortion-and-blackmail",
    title: "Sextortion & Online Blackmail",
    shortSummary: "Coercing someone with threats to expose intimate images or private information.",
    definition:
      "Sextortion is a form of blackmail where someone threatens to release intimate images, videos, or private information unless the target pays money, sends more images, or complies with demands.",
    example:
      "Illustrative example: A person demands money via mobile transfer, threatening to send private screenshots to the target's family and employer.",
    warningSigns: [
      "Urgent demands for money, gift cards, or additional photos under threat of exposure.",
      "Claims that they have already contacted your friends or followers.",
    ],
    potentialImpact: [
      "Extreme anxiety, financial loss, and feeling trapped.",
    ],
    safetyActions: [
      "Do not pay or send more images—paying rarely stops blackmail and often leads to further demands.",
      "Stop engaging with the person, tighten account privacy, and contact a trusted support organization.",
    ],
    evidenceActions: [
      "Preserve screenshots of the threats, payment demands, account handles, and phone numbers or payment IDs before blocking.",
    ],
    contextNote:
      "Sextortion is coercion, not a consensual transaction. Support is available regardless of how the initial contact started.",
    contentWarning: "Discusses blackmail and coercion.",
  },
  {
    slug: "doxxing-and-private-info",
    title: "Doxxing & Exposure of Private Information",
    shortSummary: "Publishing home addresses, phone numbers, or IDs without consent to intimidate.",
    definition:
      "Doxxing is the non-consensual publishing of private identifying information—such as a home address, personal phone number, workplace, or family details—often to invite harassment or offline danger.",
    example:
      "Illustrative example: A user posts a woman's personal phone number in a public channel and encourages followers to call and harass her.",
    warningSigns: [
      "Sudden influx of calls or messages from strangers.",
      "Screenshots of your private contact details appearing in public posts.",
    ],
    potentialImpact: [
      "Immediate privacy loss and physical safety risk.",
    ],
    safetyActions: [
      "Report the post for sharing private/confidential information immediately.",
      "Consider temporarily changing phone privacy settings or alerting trusted family/employers.",
    ],
    evidenceActions: [
      "Record the URL and timestamp of the post exposing the information before it is removed.",
    ],
    contextNote:
      "Sharing publicly listed business contact info is different from maliciously exposing private personal details.",
  },
  {
    slug: "impersonation-and-fake-accounts",
    title: "Impersonation & Fake Accounts",
    shortSummary: "Creating fraudulent profiles using someone's name or photos to deceive or harass.",
    definition:
      "Impersonation occurs when someone creates a fake profile pretending to be you—using your name, photos, or bio—to damage your reputation, scam your contacts, or post abusive content in your name.",
    example:
      "Illustrative example: A fake account using a woman's photo sends offensive messages to her colleagues to get her into trouble.",
    warningSigns: [
      "Friends asking why you created a second account or sent strange messages.",
      "Accounts copying your exact profile picture and handle with slight spelling changes.",
    ],
    potentialImpact: [
      "Damage to personal and professional trust.",
    ],
    safetyActions: [
      "Report the account using the platform's 'Pretending to be me' impersonation workflow.",
      "Let trusted contacts know which account is genuinely yours.",
    ],
    evidenceActions: [
      "Copy the fake profile URL, username, and screenshots showing your copied photos or bio.",
    ],
    contextNote:
      "Clearly labelled fan or parody accounts differ from deceptive impersonation intended to harm or mislead.",
  },
  {
    slug: "gender-based-hate-speech",
    title: "Gender-Based Hate Speech & Targeted Abuse",
    shortSummary: "Dehumanizing language, slurs, or calls for exclusion targeting women.",
    definition:
      "Gender-based hate speech attacks, degrades, or calls for the exclusion or harm of women and girls as a group, or targets an individual woman using gendered slurs and stereotypes.",
    example:
      "Illustrative example: Commenters declare that women should be banned from public speaking and flood a speaker's page with gendered insults.",
    warningSigns: [
      "Dehumanizing comparisons, gendered slurs, or claims that women are inferior.",
    ],
    potentialImpact: [
      "Hostile online environments that push women out of public dialogue.",
    ],
    safetyActions: [
      "Use keyword filters, comment moderation, and platform hate-speech reporting tools.",
    ],
    evidenceActions: [
      "Preserve the full comment alongside the parent post so context is clear.",
    ],
    contextNote:
      "Criticism of someone's ideas or work is not hate speech; attacking someone because of their gender is.",
  },
  {
    slug: "technology-facilitated-coercive-control",
    title: "Technology-Facilitated Coercive Control",
    shortSummary: "Using devices, passwords, or tracking to monitor and isolate a partner or family member.",
    definition:
      "Coercive control through technology happens when a partner or family member demands passwords, checks messages without consent, installs spyware, or restricts someone's access to phones or bank accounts.",
    example:
      "Illustrative example: A partner insists on having all social media passwords and tracks GPS location continuously to isolate someone from friends.",
    warningSigns: [
      "Someone demanding your phone passcode or reading private chats.",
      "Unknown apps, shared cloud albums, or location tracking enabled on your device.",
    ],
    potentialImpact: [
      "Loss of autonomy, isolation from support networks, and safety risks.",
    ],
    safetyActions: [
      "Be cautious: changing passwords or turning off tracking can alert a controlling person if you live together. Plan safety steps with a trusted advocate first.",
      "Check trusted devices and active sessions when it is safe to do so.",
    ],
    evidenceActions: [
      "Keep notes or screenshots in a safe place that the controlling person cannot access.",
    ],
    contextNote:
      "Safety planning is essential—never take technical steps that might put you at immediate physical risk.",
  },
  {
    slug: "grooming-and-online-exploitation",
    title: "Grooming & Online Exploitation",
    shortSummary: "Manipulative trust-building online to exploit young people or vulnerable users.",
    definition:
      "Online grooming is when someone builds an emotional connection or trust with a child, adolescent, or vulnerable person online in order to manipulate, sexually exploit, or coerce them.",
    example:
      "Illustrative example: An adult poses as a peer, offers gifts or praise, and gradually pressures a teenager to share private photos and keep the chat secret.",
    warningSigns: [
      "Requests for secrecy ('don't tell your parents or friends').",
      "Escalating requests for private photos, video calls, or offline meetings.",
    ],
    potentialImpact: [
      "Long-term psychological harm and risk of offline exploitation.",
    ],
    safetyActions: [
      "Stop contact immediately, block the account, and involve a trusted adult, school counselor, or support organization.",
    ],
    evidenceActions: [
      "Preserve chat logs, usernames, and profile URLs safely without deleting the thread prematurely if safe to keep.",
    ],
    contextNote:
      "Responsibility always lies with the person engaging in exploitation, never with the young person targeted.",
    contentWarning: "Discusses online grooming and exploitation.",
  },
  {
    slug: "coordinated-harassment-mob-attacks",
    title: "Coordinated Harassment & Mob Attacks",
    shortSummary: "Organized pile-ons where groups brigade an account with hostile messages or mass reports.",
    definition:
      "Coordinated harassment (brigading or dogpiling) happens when multiple accounts work together—or are directed by an influencer or channel—to flood someone's replies, DMs, or reporting tools.",
    example:
      "Illustrative example: A channel tells followers to 'go to her page and report her until her account is gone,' resulting in hundreds of abusive replies.",
    warningSigns: [
      "Sudden spike in hostile comments from accounts that don't normally follow you.",
      "Repeated copy-pasted insults or calls to mass-report your profile.",
    ],
    potentialImpact: [
      "Overwhelming stress and wrongful account suspension from coordinated false reports.",
    ],
    safetyActions: [
      "Temporarily limit who can comment or message you, and mute keywords.",
      "Ask trusted friends or colleagues to help monitor or filter your notifications so you don't have to read every message.",
    ],
    evidenceActions: [
      "Document the original post or channel that instigated the pile-on, along with representative examples.",
    ],
    contextNote:
      "Widespread public disagreement on a topic differs from organized calls to harass or silence a specific person.",
  },
];

export const WARNING_SIGNS_CHECKLIST = [
  "Escalating unwanted contact after you have asked the person to stop or blocked them.",
  "Threats involving private personal information (home address, phone number) or intimate images.",
  "Attempts to control your online activity, demand passwords, or monitor your location.",
  "Fake accounts impersonating you or contacting your friends, family, or coworkers.",
  "Repeated harassment following you across multiple platforms (e.g., from TikTok to Telegram).",
  "Threats to contact your family, friends, employer, or school unless you comply with demands.",
];

export const EVIDENCE_PRESERVATION_GUIDE = {
  whatToPreserve: [
    "Unedited full-screen screenshots showing the message, the sender's username, and visible dates/times.",
    "Full conversation context (messages before and after, not just a cropped single line).",
    "Exact account usernames (@handles) and full profile URLs.",
    "Specific post, video, or comment URLs.",
    "Platform indicators (which app/platform, group or channel name).",
    "Original media files or continuous screen recordings where lawfully accessible.",
  ],
  whatToAvoid: [
    "Do not edit, crop out context, or draw over original screenshots—keep untouched originals separate.",
    "Do not delete conversations prematurely if it is safe to retain them, as platform deletion may be permanent.",
    "Do not confront, threaten, or negotiate with an abusive or blackmailing person.",
    "Do not publicly repost sensitive evidence or intimate imagery—this can cause further harm and privacy loss.",
  ],
  integrityDistinction:
    "Preserving evidence—including taking unedited screenshots, recording timestamps, or generating SHA-256 hashes—records what was visible on your screen at a given time. It does not by itself prove that an allegation is legally true or that a platform account belongs to a specific real-world person.",
};

export const DOCUMENTED_CASES: DocumentedCase[] = [
  {
    id: "cir-no-safe-scroll-2025",
    title: "No Safe Scroll: Investigating Gendered Hate Speech on TikTok and YouTube in Ethiopia",
    region: "Ethiopia",
    year: "2025",
    abuseTypes: ["Gender-Based Hate Speech", "Targeted Harassment", "Doxxing", "Threats"],
    recordType: "Research Report",
    summary:
      "Published by the Centre for Information Resilience (CIR) in April 2025, researchers manually analyzed 17,082 comments across Amharic, Afaan Oromo, Tigrigna, and English on over 600 Ethiopian YouTube and TikTok accounts. The study documented how gendered abuse, sexualization, and threats silence Ethiopian women journalists, activists, and content creators, pushing many to self-censor or withdraw from public spaces.",
    sourceName: "Centre for Information Resilience (CIR)",
    sourceUrl: "https://www.info-res.org/",
  },
  {
    id: "unesco-the-chilling-2022",
    title: "The Chilling: Global Trends in Online Violence Against Women Journalists",
    region: "Global (125 countries)",
    year: "2022",
    abuseTypes: ["Coordinated Harassment", "Disinformation", "Threats & Intimidation"],
    recordType: "Research Report",
    summary:
      "Commissioned by UNESCO and conducted by the International Center for Journalists (ICFJ), this global study surveyed over 900 journalists across 125 countries and analyzed over 2.5 million social media posts. Nearly 73% of surveyed women journalists reported experiencing online violence, with findings showing frequent links between coordinated digital attacks, disinformation campaigns, and offline physical threats.",
    sourceName: "UNESCO & ICFJ",
    sourceUrl: "https://www.unesco.org/en/articles/chilling-global-trends-online-violence-against-women-journalists",
  },
  {
    id: "amnesty-toxic-twitter-2018",
    title: "#ToxicTwitter: Violence and Abuse Against Women Online",
    region: "United Kingdom & United States",
    year: "2018",
    abuseTypes: ["Targeted Harassment", "Gendered & Intersectional Abuse", "Doxxing"],
    recordType: "Documented Investigation",
    summary:
      "Amnesty International investigated online violence against women politicians and journalists, analyzing 900,223 tweets sent to UK women MPs in 2017 and documenting 25,688 abusive messages. The investigation found that Black and Asian women MPs were 34% more likely to receive abusive tweets than white colleagues, and highlighted inconsistent platform enforcement and opaque reporting mechanisms.",
    sourceName: "Amnesty International",
    sourceUrl: "https://www.amnesty.org/en/latest/research/2018/03/online-violence-against-women-chapter-1/",
  },
  {
    id: "un-women-tfgbv-brief",
    title: "Technology-Facilitated Violence Against Women and Girls: Global Synthesis",
    region: "Global",
    year: "2024",
    abuseTypes: ["Cyberstalking", "Image-Based Sexual Abuse", "Impersonation & Defamation"],
    recordType: "Policy & Prevalence Brief",
    summary:
      "UN Women synthesizes global research showing that approximately 38% of women globally have personally experienced direct online violence and up to 85% have witnessed it against other women. The brief emphasizes that TFGBV exists on a continuum with offline violence and highlights gaps in comparable data, legislation, and platform accountability.",
    sourceName: "UN Women",
    sourceUrl: "https://www.unwomen.org/en/what-we-do/ending-violence-against-women/faqs/tech-facilitated-gender-based-violence",
  },
  {
    id: "unfpa-virtual-is-real",
    title: "The Virtual Is Real & bodyright: Addressing Digital Bodily Autonomy",
    region: "Global",
    year: "2023",
    abuseTypes: ["Image-Based Sexual Abuse", "Deepfakes", "Sextortion"],
    recordType: "Policy & Prevalence Brief",
    summary:
      "The United Nations Population Fund (UNFPA) documents how non-consensual intimate image sharing, AI-manipulated imagery, and sextortion undermine women's and girls' bodily autonomy, forcing self-censorship and causing severe psychological harm. UNFPA advocates for stronger legal protections and survivor-centered digital safety education.",
    sourceName: "United Nations Population Fund (UNFPA)",
    sourceUrl: "https://www.unfpa.org/the-virtual-is-real",
  },
];
