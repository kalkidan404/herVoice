export type GuidePlatform =
  | "general"
  | "facebook"
  | "telegram"
  | "tiktok"
  | "instagram"
  | "youtube"
  | "x";

export interface SafetyGuideItem {
  slug: string;
  title: string;
  platform: GuidePlatform;
  description: string;
  readingTime: string;
  audience: string;
  steps: string[];
  safetyConsiderations: string[];
  evidenceTips: string[];
  officialLinks: { label: string; url: string }[];
  lastReviewed: string;
}

export const PLATFORM_FILTERS: { key: "all" | GuidePlatform; label: string }[] = [
  { key: "all", label: "ALL PLATFORMS" },
  { key: "general", label: "GENERAL" },
  { key: "facebook", label: "FACEBOOK" },
  { key: "telegram", label: "TELEGRAM" },
  { key: "tiktok", label: "TIKTOK" },
  { key: "instagram", label: "INSTAGRAM" },
  { key: "youtube", label: "YOUTUBE" },
  { key: "x", label: "X" },
];

const OFFICIAL_URLS: Record<GuidePlatform, { label: string; url: string }[]> = {
  general: [
    { label: "UN Women TFGBV Resources", url: "https://www.unwomen.org/en/what-we-do/ending-violence-against-women/faqs/tech-facilitated-gender-based-violence" },
  ],
  facebook: [
    { label: "Facebook Help Center: Reporting Abuse", url: "https://www.facebook.com/help/181495968648557" },
    { label: "Facebook Help Center: Privacy & Safety", url: "https://www.facebook.com/help/privacy" },
  ],
  telegram: [
    { label: "Telegram Support & Reporting", url: "https://telegram.org/support" },
    { label: "Telegram FAQ: Privacy & Security", url: "https://telegram.org/faq#privacy-and-security" },
  ],
  tiktok: [
    { label: "TikTok Safety Center: Reporting", url: "https://www.tiktok.com/safety/en/reporting" },
    { label: "TikTok Help Center: Privacy Controls", url: "https://support.tiktok.com/en/account-and-privacy/account-privacy-settings" },
  ],
  instagram: [
    { label: "Instagram Help Center: Reporting Abuse", url: "https://help.instagram.com/292270539149218" },
    { label: "Instagram Help Center: Privacy & Safety", url: "https://help.instagram.com/116024195217477" },
  ],
  youtube: [
    { label: "YouTube Help: Reporting Content", url: "https://support.google.com/youtube/answer/2802027" },
    { label: "YouTube Help: Privacy Settings", url: "https://support.google.com/youtube/answer/2801895" },
  ],
  x: [
    { label: "X Help Center: Reporting Violations", url: "https://help.twitter.com/en/rules-and-policies/how-to-report-violations" },
    { label: "X Help Center: Privacy & Safety", url: "https://help.twitter.com/en/safety-and-security" },
  ],
};

function makeGuide(
  slug: string,
  title: string,
  platform: GuidePlatform,
  description: string,
  steps: string[],
  safetyConsiderations: string[],
  evidenceTips: string[],
  readingTime = "4 min read",
  audience = "General users",
): SafetyGuideItem {
  return {
    slug,
    title,
    platform,
    description,
    readingTime,
    audience,
    steps,
    safetyConsiderations,
    evidenceTips,
    officialLinks: OFFICIAL_URLS[platform],
    lastReviewed: "2026-12-05",
  };
}

export const SAFETY_GUIDES: SafetyGuideItem[] = [
  // GENERAL (7)
  makeGuide(
    "general-online-harassment",
    "What to Do When Experiencing Online Harassment",
    "general",
    "Immediate, calm first steps when someone targets or harasses you online.",
    [
      "Pause and step away from the screen if you feel overwhelmed; you do not need to reply immediately.",
      "Do not confront, argue with, or threaten the abusive account.",
      "Capture unedited screenshots or a screen recording before blocking or muting.",
      "Use platform mute, restrict, or block controls to stop further notifications.",
      "Reach out to a trusted friend, family member, or verified support organization.",
    ],
    ["Blocking can sometimes make a person realize they were blocked and switch to another account; consider 'Restrict' or 'Mute' if you need a quieter option."],
    ["Save the sender's username, profile URL, visible date/time, and full conversation context."],
    "4 min read",
  ),
  makeGuide(
    "general-preserve-digital-evidence",
    "How to Preserve Digital Evidence Safely",
    "general",
    "How to record screenshots, URLs, and context without altering original files.",
    [
      "Take full-screen, unedited screenshots that show the username, message text, and date/time.",
      "Copy the exact profile URL and post/comment URL into a secure note.",
      "If a conversation is long, scroll slowly while recording or take overlapping screenshots so context is preserved.",
      "Keep untouched original files in a private folder or encrypted cloud storage.",
    ],
    ["Never publicly repost abusive screenshots or intimate material, as this can escalate harm."],
    ["Preserving evidence documents what was visible on your screen; it does not by itself prove legal guilt."],
    "5 min read",
  ),
  makeGuide(
    "general-secure-personal-accounts",
    "How to Secure Personal Accounts",
    "general",
    "Essential password, two-factor authentication, and recovery hygiene.",
    [
      "Use a unique, long passphrase for your primary email first, then for each social account.",
      "Turn on two-factor authentication (2FA) using an authenticator app rather than SMS where possible.",
      "Check your email and social recovery options (backup email, phone number) and remove any you do not recognize.",
      "Review active login sessions and sign out of unfamiliar devices.",
    ],
    ["If a controlling partner monitors your phone, changing passwords suddenly may alert them—plan safely with a trusted advocate first."],
    ["Take a screenshot of any suspicious login alert (device type, approximate time) before signing out."],
    "5 min read",
  ),
  makeGuide(
    "general-phishing-suspicious-links",
    "How to Recognize Phishing & Suspicious Links",
    "general",
    "Spotting fake login pages, urgent impersonation messages, and credential traps.",
    [
      "Check the sender's actual address or handle, not just their display name.",
      "Be skeptical of urgent messages claiming your account will be deleted or asking you to verify your password via a link.",
      "Never enter your password or 2FA code after clicking a link in a DM or SMS; open the official app or website directly instead.",
      "If you already clicked a suspicious link, change your password immediately from a clean device and enable 2FA.",
    ],
    ["Attackers sometimes send fake 'copyright violation' or 'leaked photo' links to trick targets into handing over login credentials."],
    ["Copy the suspicious message text and link URL without clicking it, and save a screenshot of the sender profile."],
    "4 min read",
  ),
  makeGuide(
    "general-protect-personal-info",
    "How to Protect Personal Information Online",
    "general",
    "Reducing doxxing risks by auditing phone numbers, locations, and public tags.",
    [
      "Search your own name and phone number to see what is publicly visible.",
      "Turn off automatic location tagging on photos and posts.",
      "Set phone number and email visibility to 'Only me' or 'Contacts' across messaging and social apps.",
      "Ask friends not to tag your workplace, school, or home neighborhood in public posts.",
    ],
    ["Even public profile photos can sometimes be reverse-image searched; use distinct photos for private vs. public accounts."],
    ["If someone posts your private info without consent, save the URL and report it for doxxing immediately."],
    "4 min read",
  ),
  makeGuide(
    "general-threats-and-blackmail",
    "How to Respond to Threats & Blackmail (Sextortion)",
    "general",
    "Safe steps if someone threatens to share private images or demands money.",
    [
      "Stop communicating with the person—do not pay money, send more images, or negotiate.",
      "Preserve screenshots of all threats, payment demands, usernames, and payment handles.",
      "Report the account to the platform using intimate-image or extortion reporting options.",
      "If you are in immediate physical danger, contact emergency services (e.g., 991 in Ethiopia) or a trusted person.",
    ],
    ["Paying blackmailers rarely ends the threats and usually leads to repeated demands. You are not at fault."],
    ["Keep a record of any phone numbers, bank/mobile-money handles, or URLs sent by the blackmailer."],
    "5 min read",
  ),
  makeGuide(
    "general-safer-reporting-plan",
    "How to Prepare a Safer Reporting Plan",
    "general",
    "Planning how and when to report while protecting your device and privacy.",
    [
      "Decide who you want to report to: the platform, a support organization, an employer/school, or law enforcement.",
      "Use a private browser window or a device that an abusive person cannot access.",
      "Organize your preserved screenshots, URLs, and dates in chronological order.",
      "Check SafeVoice's Support Directory (/support) for legal aid or psychosocial support before taking next steps.",
    ],
    ["On a shared device, remember to clear browser history or use SafeVoice's Quick Exit button."],
    ["Keep your SafeVoice tracking code in a safe place if you submit an anonymous report."],
    "4 min read",
  ),

  // FACEBOOK (6)
  makeGuide(
    "facebook-reporting-abuse",
    "Facebook: Reporting Abusive Content & Accounts",
    "facebook",
    "How to report posts, comments, messages, and profiles on Facebook.",
    [
      "Open the specific post, comment, message, or profile you want to report.",
      "Select the three-dots menu (...) on the content or profile and choose 'Report' or 'Find support or report'.",
      "Select the category that best matches (Harassment, Hate speech, Sharing private images, or Pretending to be someone).",
      "Follow the on-screen prompts to submit the report to Facebook's moderation team.",
    ],
    ["Reporting is confidential—Facebook does not tell the reported user who submitted the report."],
    ["Take screenshots and copy the profile/post URL before reporting, in case the content is removed or becomes inaccessible."],
  ),
  makeGuide(
    "facebook-blocking-restricting",
    "Facebook: Blocking & Restricting Accounts",
    "facebook",
    "Choosing between Blocking, Restricting, or Unfriending on Facebook.",
    [
      "To block someone: open their profile, tap the three-dots menu (...), select 'Block', and confirm.",
      "To restrict someone quietly: add them to your 'Restricted' friends list so they only see your Public posts without being unfriended or notified.",
      "In Messenger, you can also use 'Restrict' to hide a chat and mute notifications without blocking.",
    ],
    ["Blocking removes the person from your friends list and prevents them from seeing your profile; if you fear retaliation, 'Restrict' is less noticeable."],
    ["Save the person's profile URL before blocking, because you will not be able to open their profile easily afterward."],
  ),
  makeGuide(
    "facebook-privacy-settings",
    "Facebook: Reviewing Privacy Settings",
    "facebook",
    "Limiting who can see your posts, friend list, and contact details on Facebook.",
    [
      "Open Settings & Privacy > Settings > Privacy Checkup.",
      "Set 'Who can see your future posts' to Friends (or Only me).",
      "Limit who can see your friends list, email address, and phone number.",
      "Turn on Profile and Tagging review so you approve tags before they appear on your timeline.",
    ],
    ["Review 'Limit Past Posts' if you previously shared personal updates publicly."],
    ["Check your public view ('View As') to confirm what strangers can see."],
  ),
  makeGuide(
    "facebook-login-sessions",
    "Facebook: Securing Login Sessions",
    "facebook",
    "Checking where you are logged in and removing unrecognized devices.",
    [
      "Go to Settings & Privacy > Settings > Accounts Center > Password and security.",
      "Open 'Where you're logged in' and review the list of devices and locations.",
      "Select any unfamiliar device and choose 'Log out', then change your password.",
    ],
    ["If a controlling partner knows your password, logging them out without changing your password will not stop re-entry."],
    ["Screenshot unfamiliar login entries (device model and timestamp) before logging them out."],
  ),
  makeGuide(
    "facebook-two-factor-auth",
    "Facebook: Enabling Two-Factor Authentication",
    "facebook",
    "Adding an authenticator app or security key to protect your Facebook login.",
    [
      "Open Accounts Center > Password and security > Two-factor authentication.",
      "Select your Facebook account and choose 'Authentication app' (recommended over SMS).",
      "Scan the QR code in your authenticator app and save your recovery codes offline.",
    ],
    ["Keep backup recovery codes somewhere private in case you lose your phone."],
    ["Turn on login alerts so you are notified of unrecognized sign-in attempts."],
  ),
  makeGuide(
    "facebook-preserving-evidence",
    "Facebook: Preserving Evidence Before Reporting or Blocking",
    "facebook",
    "Capturing Facebook profile URLs, comment permalinks, and Messenger context.",
    [
      "Tap the timestamp of a post or comment to open its direct URL and copy it.",
      "Open the abusive account's profile and copy its full profile URL.",
      "Capture unedited screenshots showing the profile name, message/comment text, and timestamp.",
    ],
    ["Once you block someone on Facebook, you can no longer view their profile or past comments easily."],
    ["Store screenshots and URLs together in a dated folder."],
  ),

  // TELEGRAM (6)
  makeGuide(
    "telegram-reporting-abuse",
    "Telegram: Reporting Abusive Users & Messages",
    "telegram",
    "Reporting harassment, spam, or non-consensual content on Telegram.",
    [
      "In a group or channel, tap or right-click the abusive message and select 'Report'.",
      "Choose the reason (Violence, Personal details, Pornography, or Other) and add a brief note.",
      "For severe or persistent abuse, you can also contact Telegram's official abuse/support channels.",
    ],
    ["Telegram cannot read Secret Chats (end-to-end encrypted), so reporting works primarily for public channels, groups, and cloud chats."],
    ["Take screenshots showing the sender's username (@handle) and message before deleting or blocking."],
  ),
  makeGuide(
    "telegram-blocking-contacts",
    "Telegram: Blocking Unwanted Contacts",
    "telegram",
    "Stopping unwanted messages and calls from an account on Telegram.",
    [
      "Open the chat with the user, tap their profile name at the top, and open the menu.",
      "Select 'Block User' to prevent them from messaging or calling you.",
      "Note that in Telegram, deleting a chat offers 'Also delete for [user]'—avoid deleting if you still need to preserve evidence on your side.",
    ],
    ["If someone has your phone number, they may still try reaching you on other apps unless you also adjust phone privacy."],
    ["Record the user's @username (if set) and phone number (if visible) before blocking."],
  ),
  makeGuide(
    "telegram-phone-profile-privacy",
    "Telegram: Reviewing Phone Number & Profile Privacy",
    "telegram",
    "Hiding your phone number, profile photos, and last-seen status on Telegram.",
    [
      "Go to Settings > Privacy and Security.",
      "Set 'Phone Number' -> 'Who can see my phone number' to 'Nobody', and 'Who can find me by my number' to 'My Contacts'.",
      "Restrict 'Profile Photos', 'Forwarded Messages', 'Calls', and 'Groups & Channels' to 'My Contacts' or 'Nobody'.",
    ],
    ["Setting 'Forwarded Messages' to 'Nobody' stops others from linking forwarded messages back to your account."],
    ["Verify your public username (@handle) does not contain your real name or phone number."],
  ),
  makeGuide(
    "telegram-active-sessions",
    "Telegram: Reviewing Active Sessions",
    "telegram",
    "Checking if another device or web browser is logged into your Telegram account.",
    [
      "Open Settings > Devices (Active Sessions).",
      "Inspect every listed device, app version, and last active time.",
      "Tap any unrecognized session and choose 'Terminate Session' (or 'Terminate All Other Sessions').",
    ],
    ["If someone scanned your Telegram Web QR code on another computer, it will appear here."],
    ["Screenshot unrecognized session details before terminating them."],
  ),
  makeGuide(
    "telegram-two-step-verification",
    "Telegram: Enabling Two-Step Verification",
    "telegram",
    "Adding a cloud password so SMS codes alone cannot hijack your Telegram account.",
    [
      "Go to Settings > Privacy and Security > Two-Step Verification.",
      "Set a strong password that you do not use anywhere else.",
      "Add a recovery email you control and keep it secure with 2FA.",
    ],
    ["Without Two-Step Verification, anyone with temporary access to your SIM or SMS messages could log into your Telegram."],
    ["Never share your Telegram login code with anyone, even accounts claiming to be 'Telegram Support'."],
  ),
  makeGuide(
    "telegram-groups-channels-privacy",
    "Telegram: Understanding Public Groups, Channels & Private Chats",
    "telegram",
    "How visibility, usernames, and message deletion work differently across Telegram spaces.",
    [
      "Public channels and groups are searchable and viewable by anyone—anything you post there is public.",
      "In private 1-on-1 chats, either side can delete messages for both participants at any time.",
      "Because messages can be deleted remotely, capture screenshots or screen recordings promptly if you are documenting abuse.",
    ],
    ["Joining a public group can expose your display name and profile photo to other members unless restricted in Privacy settings."],
    ["Record the public group/channel @username and message link ('Copy Link') when documenting public harassment."],
  ),

  // TIKTOK (5)
  makeGuide(
    "tiktok-reporting-abuse",
    "TikTok: Reporting Videos, Comments & Accounts",
    "tiktok",
    "Using TikTok's reporting tools for abusive videos, comments, and profiles.",
    [
      "To report a video: tap the Share arrow > 'Report' and choose the violation category.",
      "To report a comment: press and hold the comment > 'Report'.",
      "To report an account: open the profile > Share/More (...) > 'Report' > 'Report account'.",
    ],
    ["TikTok also lets you filter out keywords in comments so you do not have to see specific slurs."],
    ["Copy the video link and capture screenshots of abusive comments before reporting or filtering."],
  ),
  makeGuide(
    "tiktok-blocking-users",
    "TikTok: Blocking Users",
    "tiktok",
    "Blocking accounts from viewing, commenting, or messaging you on TikTok.",
    [
      "Open the user's profile and tap the Share/More icon at the top right.",
      "Select 'Block' and confirm.",
      "To block multiple commenters at once, press and hold a comment > 'Manage multiple comments' > select up to 100 comments > 'More' > 'Block accounts'.",
    ],
    ["Bulk comment management is helpful during coordinated pile-ons."],
    ["Save the account @username before blocking."],
  ),
  makeGuide(
    "tiktok-comment-message-privacy",
    "TikTok: Reviewing Comment & Message Privacy",
    "tiktok",
    "Controlling who can comment, duet, stitch, and send direct messages.",
    [
      "Open Profile > Menu > Settings and privacy > Privacy.",
      "Consider switching to a Private account if you are experiencing targeted harassment.",
      "Review 'Comments', 'Direct messages', 'Duet', and 'Stitch' and set them to 'Friends' or 'No one'.",
      "Enable 'Filter all comments' or add custom filtered keywords.",
    ],
    ["Turning off Downloads stops others from easily saving and re-uploading your videos."],
    ["Keep a record of any harassing DMs before restricting messages."],
  ),
  makeGuide(
    "tiktok-securing-account",
    "TikTok: Securing Account Access",
    "tiktok",
    "Enabling 2-step verification and checking logged-in devices on TikTok.",
    [
      "Go to Settings and privacy > Security > 2-step verification.",
      "Turn on 2-step verification using an authenticator app or trusted method.",
      "Open 'Manage devices' to remove any device you do not recognize.",
    ],
    ["Use a strong, unique password and keep your linked email account protected."],
    ["Save screenshots of any suspicious security alerts."],
  ),
  makeGuide(
    "tiktok-preserving-links-evidence",
    "TikTok: Preserving Links & Evidence",
    "tiktok",
    "Saving video URLs, @handles, and comment context on TikTok.",
    [
      "Tap Share > 'Copy link' on the video to save its canonical URL.",
      "Screenshot the video, the visible caption, and the abusive comment together.",
      "Note the exact @username of both the video creator and any harassing commenters.",
    ],
    ["Creators can delete comments or videos at any time, so capture evidence promptly."],
    ["Keep original screenshots uncropped so timestamps and handles remain visible."],
  ),

  // INSTAGRAM (6)
  makeGuide(
    "instagram-reporting-abuse",
    "Instagram: Reporting Abusive Accounts, Posts & Messages",
    "instagram",
    "Reporting harassment, hate speech, impersonation, and intimate image abuse on Instagram.",
    [
      "Open the post, story, DM, or profile and tap the three-dots menu (...).",
      "Select 'Report' and choose the reason (Bullying or harassment, Nudity/intimate images, Pretending to be someone, etc.).",
      "Follow the prompts to submit.",
    ],
    ["Instagram does not notify the reported account of who reported them."],
    ["Screenshot DMs and copy post/profile URLs before reporting."],
  ),
  makeGuide(
    "instagram-blocking-restricting",
    "Instagram: Blocking & Restricting Users",
    "instagram",
    "Using Block vs. Restrict to manage unwanted contact quietly.",
    [
      "To Restrict quietly: open their profile > three-dots (...) > 'Restrict'. Their comments on your posts will only be visible to them, and DMs move to Message Requests without 'Seen' receipts.",
      "To Block: open their profile > three-dots (...) > 'Block'. You can choose to block the account and any new accounts they may create.",
    ],
    ["'Restrict' is designed specifically to reduce escalation because the other person is not alerted."],
    ["Copy the profile @username and URL before blocking."],
  ),
  makeGuide(
    "instagram-account-privacy",
    "Instagram: Reviewing Account Privacy & Hidden Words",
    "instagram",
    "Setting your account private and filtering offensive comments and DMs.",
    [
      "Go to Settings and activity > Account privacy and toggle 'Private account' if needed.",
      "Go to 'Hidden Words' and turn on 'Hide comments', 'Advanced comment filtering', and 'Hide message requests'.",
      "Add custom words, phrases, or emojis you want filtered automatically.",
    ],
    ["Review 'Tags and mentions' to stop strangers from tagging you in spam or harassing posts."],
    ["Hidden comments are still stored by Instagram if you need to inspect or screenshot them later."],
  ),
  makeGuide(
    "instagram-login-activity",
    "Instagram: Reviewing Login Activity",
    "instagram",
    "Checking active sessions in Accounts Center and removing unknown logins.",
    [
      "Open Settings and activity > Accounts Center > Password and security > Where you're logged in.",
      "Review all devices and locations.",
      "Log out of any unfamiliar session and update your password immediately.",
    ],
    ["If your Instagram is linked to Facebook in Accounts Center, secure both."],
    ["Screenshot unfamiliar login locations/times before logging them out."],
  ),
  makeGuide(
    "instagram-two-factor-auth",
    "Instagram: Enabling Two-Factor Authentication",
    "instagram",
    "Protecting your Instagram login with an authenticator app.",
    [
      "Open Accounts Center > Password and security > Two-factor authentication.",
      "Choose 'Authentication app' and follow the setup steps.",
      "Save your backup recovery codes in a safe place.",
    ],
    ["Avoid SMS-only 2FA if you are concerned about SIM-swap risks."],
    ["Check that your contact email and phone number in Personal Details belong only to you."],
  ),
  makeGuide(
    "instagram-preserving-evidence",
    "Instagram: Preserving Message & Post Evidence",
    "instagram",
    "Capturing Instagram DMs, posts, and story context safely.",
    [
      "On a post, tap the Share/menu icon > 'Copy link' to save the exact URL.",
      "In DMs, take unedited screenshots showing the sender's @username and timestamps.",
      "For disappearing content or fast-scrolling chats, use SafeVoice Live Capture on desktop or screen recording.",
    ],
    ["Remember that Instagram notifies senders if you screenshot Vanish Mode or disappearing photos—use caution."],
    ["Save the profile URL alongside every screenshot."],
  ),

  // YOUTUBE (5)
  makeGuide(
    "youtube-reporting-videos-comments",
    "YouTube: Reporting Abusive Videos & Comments",
    "youtube",
    "Flagging harassing videos and comments for YouTube review.",
    [
      "Under a video, open the menu (...) > 'Report' and choose 'Harassment or bullying' or 'Hateful or abusive content'.",
      "On a comment, click the three-dots menu next to the comment > 'Report'.",
      "Include timestamps if the abuse occurs at a specific point in a video.",
    ],
    ["Reporting is anonymous to the channel owner."],
    ["Copy the exact comment link (right-click the comment timestamp > Copy link) before reporting."],
  ),
  makeGuide(
    "youtube-reporting-channels",
    "YouTube: Reporting Channels",
    "youtube",
    "Reporting an entire channel for harassment, impersonation, or threats.",
    [
      "Open the channel's About / description section and select the flag/Report user option.",
      "Choose the relevant category (Harassment and cyberbullying, Impersonation, Threats, etc.).",
      "Select the specific videos or comments that demonstrate the pattern.",
    ],
    ["YouTube asks for specific video examples when reviewing channel-wide harassment."],
    ["Save the channel's canonical URL (e.g. youtube.com/channel/UC... or youtube.com/@handle)."],
  ),
  makeGuide(
    "youtube-blocking-hiding-users",
    "YouTube: Blocking or Hiding Users",
    "youtube",
    "Hiding abusive commenters from your channel and blocking interactions.",
    [
      "On your own YouTube channel, click the three-dots next to a comment > 'Hide user from channel'.",
      "In YouTube Studio > Settings > Community, add blocked words and enable 'Hold potentially inappropriate comments for review'.",
      "Hidden users are not notified that their comments are hidden from public view.",
    ],
    ["Using 'Hide user from channel' is quieter than deleting comments publicly and prevents further replies from that account."],
    ["Screenshot the comment and copy its link before hiding the user."],
  ),
  makeGuide(
    "youtube-privacy-account-security",
    "YouTube: Reviewing Privacy & Google Account Security",
    "youtube",
    "Securing the Google Account connected to your YouTube channel.",
    [
      "Open myaccount.google.com > Security.",
      "Enable 2-Step Verification and review 'Your devices' for unfamiliar logins.",
      "In YouTube Studio > Settings > Permissions, verify no unauthorized managers have access to your channel.",
    ],
    ["Because YouTube uses your Google Account, securing Google protects your channel, Gmail, and Drive together."],
    ["Review Google Security Checkup alerts if you suspect unauthorized access."],
  ),
  makeGuide(
    "youtube-preserving-urls-timestamps",
    "YouTube: Preserving Video URLs, Channel Details & Timestamps",
    "youtube",
    "Recording exact YouTube identifiers for investigation or reporting.",
    [
      "Copy the full video URL (youtube.com/watch?v=...) and note the exact timestamp (e.g., 02:14) where harassment occurs.",
      "For a specific comment, click or right-click the comment's age/timestamp (e.g., '2 days ago') to get the direct `&lc=` comment link.",
      "Copy the commenter's channel URL and take an unedited screenshot.",
    ],
    ["SafeVoice's OSINT collection module supports official YouTube Data API v3 collection for public video and `&lc=` comment URLs."],
    ["Never rely on display names alone—always save the channel URL/ID."],
  ),

  // X (5)
  makeGuide(
    "x-reporting-abuse",
    "X: Reporting Abusive Posts & Accounts",
    "x",
    "Reporting harassment, threats, doxxing, and non-consensual media on X.",
    [
      "Open the post or profile and tap the three-dots menu (...).",
      "Select 'Report post' or 'Report @username'.",
      "Choose the applicable category (Abuse & Harassment, Hateful conduct, Private information, or Non-consensual nudity).",
    ],
    ["X allows you to block or mute the account at the end of the reporting flow."],
    ["Copy the post URL and take a screenshot before reporting."],
  ),
  makeGuide(
    "x-blocking-muting",
    "X: Blocking & Muting Accounts",
    "x",
    "Understanding the difference between Mute (quiet) and Block on X.",
    [
      "To Mute quietly: open the profile or post menu (...) > 'Mute @username'. They are not notified, and you stop seeing their posts and notifications.",
      "To Block: open the profile menu (...) > 'Block @username'.",
      "You can also mute specific words or phrases in Settings > Privacy and safety > Mute and block > Muted words.",
    ],
    ["Remember that on X, blocked accounts may still be able to see public posts if they log out or use another account unless your account is Protected."],
    ["Save the post URL and @username before blocking."],
  ),
  makeGuide(
    "x-privacy-safety-settings",
    "X: Reviewing Privacy & Safety Settings",
    "x",
    "Protecting your posts, DMs, and discoverability on X.",
    [
      "Go to Settings and privacy > Privacy and safety.",
      "Under 'Audience, media and tagging', consider turning on 'Protect your posts' during active harassment.",
      "Under 'Direct Messages', restrict 'Allow message requests from' to 'No one' or 'Verified/Following' as preferred.",
      "Turn off 'Discoverability' by email or phone number.",
    ],
    ["Turning off phone/email discoverability prevents people who have your phone number from finding your X account."],
    ["Review 'Your X data / Apps and sessions' for unknown connected third-party apps."],
  ),
  makeGuide(
    "x-two-factor-auth",
    "X: Enabling Two-Factor Authentication",
    "x",
    "Using an authentication app to protect your X account.",
    [
      "Open Settings and privacy > Security and account access > Security > Two-factor authentication.",
      "Select 'Authentication app' and scan the QR code.",
      "Save your single-use backup code securely offline.",
    ],
    ["Authentication apps are available for all X accounts without requiring a paid subscription."],
    ["Check 'Apps and sessions' to revoke unfamiliar logins."],
  ),
  makeGuide(
    "x-preserving-urls-account-info",
    "X: Preserving Post URLs & Account Information",
    "x",
    "Capturing post permalinks, @handles, and full reply threads on X.",
    [
      "Click the post timestamp or Share icon > 'Copy link' to save the exact `/status/...` URL.",
      "Capture screenshots showing the full @handle (not just the display name), date, time, and parent post context.",
    ],
    ["Display names on X can be changed anytime, so always record the @username and post URL."],
    ["Avoid cropping out the timestamp or reply indicator."],
  ),
];
