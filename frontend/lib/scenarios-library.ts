export interface SyntheticParticipant {
  displayName: string;
  handle: string;
  avatarInitials: string;
  roleNote: string;
}

export interface SyntheticMessage {
  senderName: string;
  senderHandle: string;
  timestamp: string;
  body: string;
  isSelf?: boolean;
  badge?: string;
}

export interface ScenarioChoice {
  id: string;
  label: string;
  nextNodeId: string;
  reflection: string;
  advantages: string[];
  limitations: string[];
}

export interface ScenarioNode {
  id: string;
  title: string;
  sceneNote: string;
  messages: SyntheticMessage[];
  prompt?: string;
  choices?: ScenarioChoice[];
  isOutcome?: boolean;
  outcomeSummary?: string;
}

export interface LetsTalkAboutIt {
  understanding: string;
  compassionateResponse: string[];
  practicalNextSteps: string[];
  whenToSeekHelp: string[];
}

export interface FictionalScenario {
  slug: string;
  number: number;
  title: string;
  summary: string;
  themes: string[];
  interfaceType: "messaging" | "social_post" | "profile_clone" | "comment_thread";
  syntheticContext: {
    platformLabel: string;
    channelOrHandle: string;
    participants: SyntheticParticipant[];
  };
  startNodeId: string;
  nodes: Record<string, ScenarioNode>;
  letsTalkAboutIt: LetsTalkAboutIt;
}

export const EVERYDAY_SCENARIOS_TITLE = "Everyday Scenarios";

export const EVERYDAY_SCENARIOS_INTRO =
  "Sometimes online situations become uncomfortable, frightening, or difficult to understand. Explore fictional scenarios inspired by common digital experiences, discover your options, and learn how to protect yourself and support others.";

export const FICTIONAL_NOTICE =
  "These are fictional scenarios created for education and awareness. Characters, names, accounts, messages, and events are entirely fictional. They do not represent actual survivors or documented individual cases.";

export const FICTIONAL_SCENARIOS: FictionalScenario[] = [
  {
    slug: "the-fake-account",
    number: 1,
    title: "The Fake Account",
    summary:
      "A fictional university student discovers an account using her pictures and pretending to be her. The account starts following her friends and contacting people she knows.",
    themes: [
      "Impersonation",
      "Identity misuse",
      "Fake profiles",
      "Evidence preservation",
      "Reporting and account security",
    ],
    interfaceType: "profile_clone",
    syntheticContext: {
      platformLabel: "Fictional Social Network (CampusGram)",
      channelOrHandle: "@rahel.m_real vs @rahel.m.official_",
      participants: [
        {
          displayName: "Rahel M. (Fictional Student)",
          handle: "@rahel.m_real",
          avatarInitials: "RM",
          roleNote: "Original account holder",
        },
        {
          displayName: "Rahel M. (Fictional Impersonator)",
          handle: "@rahel.m.official_",
          avatarInitials: "R*",
          roleNote: "Unverified lookalike profile",
        },
        {
          displayName: "Blen T. (Fictional Friend)",
          handle: "@blen_campus",
          avatarInitials: "BT",
          roleNote: "Classmate receiving DMs",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "A friend sends a screenshot of a lookalike profile",
        sceneNote:
          "Fictional DM from @blen_campus showing a newly created profile using Rahel's graduation photo and bio.",
        messages: [
          {
            senderName: "Blen T.",
            senderHandle: "@blen_campus",
            timestamp: "11:08 AM",
            body: "Hey, did you make a backup account? @rahel.m.official_ just followed me and asked for everyone's phone numbers for a class list.",
          },
          {
            senderName: "Rahel M. (Fake Profile Bio)",
            senderHandle: "@rahel.m.official_",
            timestamp: "Profile Bio",
            badge: "Fictional Profile",
            body: "Addis Ababa | Literature student | Lost my old account, message me here.",
          },
        ],
        prompt: "What would you try first in this situation?",
        choices: [
          {
            id: "preserve-first",
            label: "Save screenshots and the fake profile URL before doing anything else",
            nextNodeId: "preserved",
            reflection:
              "Capturing the profile URL, handle, and your friend's message first ensures you still have a record even if the impersonator deletes or renames the account.",
            advantages: [
              "Preserves the exact handle and URL before it can be changed.",
              "Gives you concrete details for platform impersonation forms.",
            ],
            limitations: [
              "Does not stop the account from messaging friends right away.",
              "You may still need to alert close contacts.",
            ],
          },
          {
            id: "confront-dm",
            label: "Message the fake account directly and demand they delete it",
            nextNodeId: "confronted",
            reflection:
              "Wanting an immediate explanation is understandable, though direct confrontation can sometimes prompt the person behind the account to block you or hide evidence.",
            advantages: [
              "Feels direct and immediate.",
            ],
            limitations: [
              "May alert the operator to block you, making it harder to view or report the profile.",
              "Can escalate hostile replies.",
            ],
          },
          {
            id: "warn-friends",
            label: "Post a brief notice to trusted friends and report the profile",
            nextNodeId: "warned",
            reflection:
              "Letting close friends know not to share personal details protects your circle while the platform reviews the report.",
            advantages: [
              "Reduces the chance that friends share phone numbers or private info.",
              "Starts the platform's impersonation review process.",
            ],
            limitations: [
              "Platform review can take time, and without saved URLs it is harder to track if the handle changes.",
            ],
          },
        ],
      },
      preserved: {
        id: "preserved",
        title: "Evidence saved, now choosing next steps",
        sceneNote:
          "You have the profile URL, screenshots of the bio, and Blen's DM. The fake account is still active.",
        messages: [
          {
            senderName: "System Note (Fictional)",
            senderHandle: "@campusgram_help",
            timestamp: "11:15 AM",
            badge: "Platform Notice",
            body: "Impersonation reports require the impersonating profile link and confirmation of your own account.",
          },
        ],
        prompt: "How do you follow up?",
        choices: [
          {
            id: "report-and-lock",
            label: "Submit the impersonation report, enable 2FA, and warn close friends privately",
            nextNodeId: "outcome_supported",
            reflection:
              "Combining reporting, account security, and quiet outreach to friends protects both your account and your contacts.",
            advantages: [
              "Prevents anyone from guessing your password or recovering your real account.",
              "Keeps friends informed without amplifying the fake profile publicly.",
            ],
            limitations: [
              "Platforms may take hours or days to act on impersonation reports.",
            ],
          },
        ],
      },
      confronted: {
        id: "confronted",
        title: "The fake account blocks you",
        sceneNote:
          "After you message them, @rahel.m.official_ blocks your main account so you can no longer view their profile.",
        messages: [
          {
            senderName: "Rahel M. (Fake Profile)",
            senderHandle: "@rahel.m.official_",
            timestamp: "11:14 AM",
            body: "You can't prove anything.",
          },
          {
            senderName: "Blen T.",
            senderHandle: "@blen_campus",
            timestamp: "11:16 AM",
            body: "It's still visible to me—do you want me to send you the link and screenshots so you can report it?",
          },
        ],
        prompt: "What can you do now?",
        choices: [
          {
            id: "ask-friend-help",
            label: "Ask Blen to send the URL and screenshots, then report and secure your account",
            nextNodeId: "outcome_supported",
            reflection:
              "Even if an account blocks you, a trusted friend can help capture the URL and submit an impersonation report.",
            advantages: [
              "Recovers the missing evidence through a trusted contact.",
              "Avoids further direct contact with the impersonator.",
            ],
            limitations: [
              "Requires coordinating with a friend while waiting for platform action.",
            ],
          },
        ],
      },
      warned: {
        id: "warned",
        title: "Friends are alerted while review is pending",
        sceneNote: "Your close friends stop replying to the fake account and send you the DMs they received.",
        messages: [
          {
            senderName: "Blen T.",
            senderHandle: "@blen_campus",
            timestamp: "11:20 AM",
            body: "Thanks for telling us. Nobody gave out your number, and three of us reported the profile.",
          },
        ],
        prompt: "What final check helps protect your own account?",
        choices: [
          {
            id: "check-security",
            label: "Check login sessions, turn on two-factor authentication, and save the report reference",
            nextNodeId: "outcome_supported",
            reflection:
              "Reviewing your own account security ensures the impersonation is not paired with an unauthorized login attempt.",
            advantages: [
              "Secures your real account and keeps a record of your report.",
            ],
            limitations: [
              "Lookalike accounts can occasionally reappear under a slightly different handle.",
            ],
          },
        ],
      },
      outcome_supported: {
        id: "outcome_supported",
        title: "Scenario Complete: Protecting Identity & Contacts",
        sceneNote: "You protected your circle, secured your real account, and preserved a clear record.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Impersonation can feel deeply unsettling because someone is using your image and social circle. Preserving the URL, securing your own account, and letting trusted friends know helps contain the harm without confronting the operator.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Impersonation happens when someone copies your name, photos, or bio to pretend to be you. Even if the account has not posted harmful content yet, using your identity to contact people you know can damage trust, trick friends into sharing private information, and make you feel unsafe.",
      compassionateResponse: [
        "Having someone pretend to be you online can feel invasive and exhausting. You are not responsible for someone else's choice to misuse your photos or name.",
        "If friends were confused at first, that is a normal reaction to deceptive profiles—it does not reflect poorly on you.",
      ],
      practicalNextSteps: [
        "Preserve the fake profile's exact URL, handle, and screenshots of copied photos or messages.",
        "Submit an impersonation report through the platform's official reporting flow.",
        "Review your own account security: enable two-factor authentication (2FA) and check active login sessions.",
        "Warn trusted contacts privately if the fake account is messaging people you know.",
      ],
      whenToSeekHelp: [
        "A trusted friend or family member who can help document the account if it blocks you.",
        "University student affairs or campus IT if the fake account is targeting classmates or using campus networks.",
        "A digital safety organization if the impersonation continues across multiple platforms or involves threats.",
      ],
    },
  },
  {
    slug: "the-group-chat",
    number: 2,
    title: "The Group Chat",
    summary:
      "A student is added to a university group chat. Members begin sharing another student's private pictures and making humiliating comments.",
    themes: [
      "Non-consensual sharing",
      "Digital harassment",
      "Bystander responsibility",
      "Supporting the targeted person",
    ],
    interfaceType: "messaging",
    syntheticContext: {
      platformLabel: "Fictional Messaging App (StudyChat)",
      channelOrHandle: "Campus Hangout (142 members)",
      participants: [
        {
          displayName: "Meron A. (Fictional Student)",
          handle: "@meron_a",
          avatarInitials: "MA",
          roleNote: "Bystander added to the group",
        },
        {
          displayName: "Yonas D. (Fictional Member)",
          handle: "@yonas_d",
          avatarInitials: "YD",
          roleNote: "Member sharing private image",
        },
        {
          displayName: "Hana G. (Fictional Student)",
          handle: "@hana_g",
          avatarInitials: "HG",
          roleNote: "Targeted classmate (not in chat)",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "Private photos appear in a large student group",
        sceneNote:
          "You open StudyChat and see a private photo of a classmate, Hana, posted without her consent, followed by mocking replies.",
        messages: [
          {
            senderName: "Yonas D.",
            senderHandle: "@yonas_d",
            timestamp: "8:22 PM",
            body: "[Shared private image — blurred in this fictional view] Look who I found from last semester lol",
          },
          {
            senderName: "Group Member 2",
            senderHandle: "@member_two",
            timestamp: "8:23 PM",
            body: "Forwarding this to the dorm group 😂",
          },
        ],
        prompt: "As a bystander in this group, what feels safest and most helpful?",
        choices: [
          {
            id: "report-dont-forward",
            label: "Do not forward or save the photo; report the message to group admins/platform and check on Hana privately",
            nextNodeId: "outcome_supportive",
            reflection:
              "Refusing to spread private images prevents further harm, while quietly checking in lets the targeted person know they are not alone.",
            advantages: [
              "Avoids storing or redistributing non-consensual private images.",
              "Gives the targeted person agency over what they want to do next.",
            ],
            limitations: [
              "Group admins may be slow to respond unless multiple people report.",
            ],
          },
          {
            id: "speak-up-public",
            label: "Reply in the group asking people to delete it and stop sharing",
            nextNodeId: "spoke_up",
            reflection:
              "Speaking up can interrupt bystander silence, though in hostile groups it can also draw hostility toward you.",
            advantages: [
              "Shows other silent members that the behavior is not acceptable.",
            ],
            limitations: [
              "May provoke mocking replies or cause the poster to delete evidence before reporting.",
            ],
          },
          {
            id: "leave-silently",
            label: "Leave the group immediately because it feels overwhelming",
            nextNodeId: "left_group",
            reflection:
              "Stepping away from toxic spaces is a valid way to protect your own well-being, and you can still offer quiet support to the person targeted.",
            advantages: [
              "Protects your own mental space and removes you from the group.",
            ],
            limitations: [
              "The targeted student may not know the images are circulating unless someone lets them know gently.",
            ],
          },
        ],
      },
      spoke_up: {
        id: "spoke_up",
        title: "The group reacts to your message",
        sceneNote: "One member deletes a reply, while another tells you to 'relax.'",
        messages: [
          {
            senderName: "Meron A. (You)",
            senderHandle: "@meron_a",
            timestamp: "8:25 PM",
            isSelf: true,
            body: "Please take this down. Sharing someone's private photos without consent is not okay.",
          },
          {
            senderName: "Group Admin",
            senderHandle: "@admin_chat",
            timestamp: "8:27 PM",
            body: "Removing the post now and muting the sender.",
          },
        ],
        prompt: "What helps Hana most afterward?",
        choices: [
          {
            id: "check-on-hana",
            label: "Send Hana a calm, private message letting her know what happened and offering support",
            nextNodeId: "outcome_supportive",
            reflection:
              "Letting her know privately—without sending the humiliating comments directly unless she asks—respects her dignity.",
            advantages: [
              "Centres her safety and choices.",
            ],
            limitations: [
              "She may feel shocked or distressed and need space.",
            ],
          },
        ],
      },
      left_group: {
        id: "left_group",
        title: "You exited the group chat",
        sceneNote: "You are no longer in the chat, but you are wondering whether Hana knows.",
        messages: [],
        prompt: "What optional step could you take next?",
        choices: [
          {
            id: "reach-out-privately",
            label: "Reach out to Hana privately or inform a trusted campus counselor",
            nextNodeId: "outcome_supportive",
            reflection:
              "Even after leaving a group, offering gentle support or connecting with a trusted campus resource can make a real difference.",
            advantages: [
              "Ensures the targeted student is not left in the dark.",
            ],
            limitations: [
              "You may not have screenshots if you left before reporting.",
            ],
          },
        ],
      },
      outcome_supportive: {
        id: "outcome_supportive",
        title: "Scenario Complete: Responsible Bystander Support",
        sceneNote: "You avoided spreading private material and prioritized the targeted student's dignity.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "When private images are shared in group chats, stopping the spread matters. Refusing to forward, reporting to admins or platforms, and offering calm, private support to the person affected helps reduce isolation.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Sharing someone's private photographs or mocking them in a group chat without consent is a form of image-based abuse and digital harassment. Even 'just watching' or forwarding a screenshot can widen the harm.",
      compassionateResponse: [
        "Seeing this happen to someone—or discovering it happened to you—can bring up shock, anger, or embarrassment.",
        "If you are the person targeted, the responsibility belongs entirely to those who shared and mocked your private photos, never to you.",
      ],
      practicalNextSteps: [
        "Never forward, download, or redistribute someone else's private images.",
        "Report the offending messages and group to the platform and group moderators.",
        "If you are the person targeted and it feels safe, note the group name, usernames, and dates before blocking.",
        "Reach out privately to offer or ask for support without shaming.",
      ],
      whenToSeekHelp: [
        "A trusted friend, sibling, or mentor who can sit with you while you decide next steps.",
        "University counseling or student welfare offices if classmates or campus groups are involved.",
        "A qualified counselor or digital safety helpline if the sharing causes severe distress or threats.",
      ],
    },
  },
  {
    slug: "the-job-opportunity",
    number: 3,
    title: "The Job Opportunity",
    summary:
      "A woman discovers an attractive online job opportunity. The recruiter gradually shifts the conversation toward private photographs and inappropriate personal requests.",
    themes: [
      "Exploitation disguised as professional opportunities",
      "Suspicious recruitment",
      "Personal information protection",
      "Recognizing coercive behavior",
    ],
    interfaceType: "messaging",
    syntheticContext: {
      platformLabel: "Fictional Professional Chat (WorkBridge)",
      channelOrHandle: "Recruiter DM • @talent_global_hr",
      participants: [
        {
          displayName: "Tigist B. (Fictional Applicant)",
          handle: "@tigist_b",
          avatarInitials: "TB",
          roleNote: "Job seeker",
        },
        {
          displayName: "Daniel K. (Fictional Recruiter)",
          handle: "@talent_global_hr",
          avatarInitials: "DK",
          roleNote: "Unverified recruiter account",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "The conversation shifts from work to personal photos",
        sceneNote:
          "After promising a well-paid remote role, the recruiter moves the chat off the job board and makes an unusual request.",
        messages: [
          {
            senderName: "Daniel K.",
            senderHandle: "@talent_global_hr",
            timestamp: "3:10 PM",
            body: "You are shortlisted for our executive assistant role. Before our director approves the contract, please send two full-length personal photos in casual wear so we can verify your 'presentation.'",
          },
          {
            senderName: "Daniel K.",
            senderHandle: "@talent_global_hr",
            timestamp: "3:11 PM",
            body: "Keep this between us—other candidates don't get this fast-track.",
          },
        ],
        prompt: "How do you respond to this request?",
        choices: [
          {
            id: "pause-verify",
            label: "Pause, do not send photos, and check the company's official website independently",
            nextNodeId: "verified_fake",
            reflection:
              "Pausing and checking official channels protects you from manipulative urgency and secrecy.",
            advantages: [
              "Prevents your personal photos or ID documents from being misused.",
              "Reveals whether the recruiter is actually affiliated with a real organization.",
            ],
            limitations: [
              "It can be disappointing if you were hoping the job was real.",
            ],
          },
          {
            id: "ask-why",
            label: "Ask why personal photos are needed for an administrative role",
            nextNodeId: "pressured",
            reflection:
              "Questioning unreasonable requests is fair, though coercive recruiters often respond with guilt or fake deadlines.",
            advantages: [
              "Tests whether the person gives a legitimate answer.",
            ],
            limitations: [
              "Gives the recruiter another chance to pressure or manipulate you.",
            ],
          },
        ],
      },
      verified_fake: {
        id: "verified_fake",
        title: "No official listing exists",
        sceneNote:
          "The company's official careers page lists no such role and warns against unofficial recruiters.",
        messages: [
          {
            senderName: "Tigist B. (You)",
            senderHandle: "@tigist_b",
            timestamp: "3:20 PM",
            isSelf: true,
            body: "(Draft unsent — deciding to preserve screenshots and end contact.)",
          },
        ],
        prompt: "What next step protects you and others?",
        choices: [
          {
            id: "preserve-block-report",
            label: "Save screenshots of the chat, block the account, and report it to the job platform",
            nextNodeId: "outcome_safe",
            reflection:
              "Preserving the chat and reporting the account helps protect other applicants without putting yourself at further risk.",
            advantages: [
              "Stops contact immediately and alerts platform moderators.",
            ],
            limitations: [
              "Scam accounts may try creating new profiles, so staying cautious with future DMs helps.",
            ],
          },
        ],
      },
      pressured: {
        id: "pressured",
        title: "The recruiter uses urgency and secrecy",
        sceneNote: "Daniel responds defensively and pushes for photos within 30 minutes.",
        messages: [
          {
            senderName: "Daniel K.",
            senderHandle: "@talent_global_hr",
            timestamp: "3:15 PM",
            body: "If you don't trust me, I'll give the offer to someone else in 30 minutes. Don't mention this to anyone.",
          },
        ],
        prompt: "Seeing this pressure tactic, what do you choose?",
        choices: [
          {
            id: "stop-now",
            label: "Stop replying, preserve the messages, and report the recruiter",
            nextNodeId: "outcome_safe",
            reflection:
              "Artificial deadlines and requests for secrecy are classic signs of exploitation. Stepping away protects your safety.",
            advantages: [
              "Ends coercive pressure before any personal photos or documents are shared.",
            ],
            limitations: [
              "Requires letting go of what sounded like a promising offer.",
            ],
          },
        ],
      },
      outcome_safe: {
        id: "outcome_safe",
        title: "Scenario Complete: Recognizing Coercive Recruitment",
        sceneNote: "You protected your personal images and reported a suspicious recruiter.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Legitimate employers do not ask for private photographs, secrecy, or off-platform personal favors to 'fast-track' a job. Stepping back and verifying independently keeps you safe.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Some abusive or exploitative actors disguise themselves as recruiters, mentors, or managers. They often start with a realistic opportunity and gradually test boundaries by asking for private photos, secrecy, or off-platform chats.",
      compassionateResponse: [
        "When you are looking for work, wanting an opportunity to be real makes complete sense. You should never feel ashamed for engaging with someone who presented themselves professionally.",
        "The manipulation belongs to the person abusing trust—not to you.",
      ],
      practicalNextSteps: [
        "Do not send personal photographs, ID copies, or financial details in response to informal requests.",
        "Verify job offers through the organization's official website or official HR email domain.",
        "Preserve screenshots of the conversation and report suspicious recruiter profiles to the job platform.",
      ],
      whenToSeekHelp: [
        "A trusted friend, family member, or career advisor to get a second opinion on an offer.",
        "University career services if the opportunity was shared in a student channel.",
        "A digital safety organization or support service if you already shared photos and are now being pressured or threatened.",
      ],
    },
  },
  {
    slug: "the-ex-who-never-leaves",
    number: 4,
    title: "The Ex Who Never Leaves",
    summary:
      "After ending a relationship, a woman begins receiving unwanted messages from new accounts whenever she blocks the previous ones.",
    themes: [
      "Cyberstalking",
      "Repeated unwanted contact",
      "Digital intimidation",
      "Safety planning and evidence preservation",
    ],
    interfaceType: "messaging",
    syntheticContext: {
      platformLabel: "Fictional Messaging App (PingMe)",
      channelOrHandle: "Message Requests",
      participants: [
        {
          displayName: "Sara H. (Fictional User)",
          handle: "@sara_h",
          avatarInitials: "SH",
          roleNote: "Recipient of repeated messages",
        },
        {
          displayName: "New Account #4 (Fictional)",
          handle: "@user_98421_alt",
          avatarInitials: "U4",
          roleNote: "Unwanted message request",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "A fourth new account appears in message requests",
        sceneNote:
          "You blocked three previous accounts after ending the relationship. Tonight, a new handle sends a message mentioning where you had coffee.",
        messages: [
          {
            senderName: "New Account #4",
            senderHandle: "@user_98421_alt",
            timestamp: "9:40 PM",
            body: "Blocking me won't work. Saw you near Bole around 5. Just talk to me for five minutes.",
          },
        ],
        prompt: "What feels like the safest next step?",
        choices: [
          {
            id: "log-and-restrict",
            label: "Save a screenshot with the handle and timestamp, do not reply, and review location/privacy settings",
            nextNodeId: "privacy_check",
            reflection:
              "Documenting repeated contact while tightening location and message-request settings helps you see patterns and reduce visibility without escalating.",
            advantages: [
              "Builds a clear timeline of repeated unwanted contact.",
              "Avoids rewarding the behavior with a response.",
            ],
            limitations: [
              "Does not immediately stop someone from creating another account, so offline safety planning also matters.",
            ],
          },
          {
            id: "reply-stop",
            label: "Reply once telling him to leave you alone",
            nextNodeId: "replied",
            reflection:
              "Setting a boundary is natural, though with persistent cyberstalking, any reply can sometimes encourage more messages.",
            advantages: [
              "States your boundary explicitly in writing.",
            ],
            limitations: [
              "May confirm that the new account reached you and trigger further messages.",
            ],
          },
        ],
      },
      privacy_check: {
        id: "privacy_check",
        title: "Checking privacy and location settings",
        sceneNote:
          "You notice an old shared calendar and photo location tags were still active, and message requests were open to everyone.",
        messages: [
          {
            senderName: "Privacy Check (Fictional)",
            senderHandle: "@pingme_security",
            timestamp: "9:48 PM",
            badge: "Settings",
            body: "Message requests restricted to contacts only. Two-factor authentication enabled.",
          },
        ],
        prompt: "Since he mentioned seeing you in person, what else helps?",
        choices: [
          {
            id: "tell-trusted-person",
            label: "Share what is happening with a trusted friend or family member and plan safe routes",
            nextNodeId: "outcome_planned",
            reflection:
              "Letting trusted people in your offline life know helps you stay supported and safer when online stalking hints at offline monitoring.",
            advantages: [
              "You do not have to carry the stress alone.",
              "Creates practical offline support.",
            ],
            limitations: [
              "May still require ongoing documentation if new accounts appear.",
            ],
          },
        ],
      },
      replied: {
        id: "replied",
        title: "More messages arrive immediately",
        sceneNote: "Within a minute of your reply, three more messages arrive.",
        messages: [
          {
            senderName: "New Account #4",
            senderHandle: "@user_98421_alt",
            timestamp: "9:42 PM",
            body: "Finally you answered. Why are you ignoring me?",
          },
        ],
        prompt: "How do you shift back to protecting your space?",
        choices: [
          {
            id: "mute-and-check",
            label: "Screenshot the messages, restrict/block the account, lock down privacy settings, and tell someone you trust",
            nextNodeId: "outcome_planned",
            reflection:
              "Disengaging, tightening privacy, and bringing in trusted support helps reduce both digital and offline risk.",
            advantages: [
              "Cuts off the back-and-forth and secures your accounts.",
            ],
            limitations: [
              "You may still feel shaken and need time to decompress.",
            ],
          },
        ],
      },
      outcome_planned: {
        id: "outcome_planned",
        title: "Scenario Complete: Safety Planning for Cyberstalking",
        sceneNote: "You documented the pattern, tightened privacy settings, and brought in trusted support.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Persistent unwanted contact across multiple accounts is exhausting and frightening—especially when someone references your offline location. Preserving records, tightening privacy, and involving trusted people helps you regain control safely.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Repeatedly creating new accounts to bypass blocks and monitor someone's whereabouts is cyberstalking. Even if individual messages sound 'polite' or 'just wanting to talk,' the pattern of ignoring clear boundaries can create real fear.",
      compassionateResponse: [
        "It is completely understandable to feel on edge when someone refuses to respect your decision to end contact.",
        "You do not owe anyone ongoing access to you, and you are not responsible for their persistence.",
      ],
      practicalNextSteps: [
        "Save screenshots of unwanted messages, account handles, and timestamps in a safe place.",
        "Avoid escalating direct confrontation if it could increase your risk.",
        "Review location sharing, shared calendars, Find My Device permissions, and account passwords/2FA.",
        "Set message requests to contacts-only where possible.",
      ],
      whenToSeekHelp: [
        "A trusted friend, relative, or housemate so someone knows your routine if the person mentions your physical location.",
        "A qualified counselor or domestic/digital safety advocate to help build a tailored safety plan.",
        "Local authorities or campus security if unwanted contact crosses into physical following or threats.",
      ],
    },
  },
  {
    slug: "the-screenshot",
    number: 5,
    title: "The Screenshot",
    summary:
      "Two friends have a private conversation. One secretly shares screenshots with a university group, and the conversation becomes public.",
    themes: [
      "Privacy violations",
      "Sharing private conversations without consent",
      "Digital boundaries",
      "Responding to public humiliation",
    ],
    interfaceType: "social_post",
    syntheticContext: {
      platformLabel: "Fictional Campus Feed (UniPulse)",
      channelOrHandle: "Class of 2027 Forum",
      participants: [
        {
          displayName: "Lidia W. (Fictional Student)",
          handle: "@lidia_w",
          avatarInitials: "LW",
          roleNote: "Person whose private chat was shared",
        },
        {
          displayName: "Nati S. (Fictional Classmate)",
          handle: "@nati_s",
          avatarInitials: "NS",
          roleNote: "Shared private DM screenshots",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "Your private chat is posted in a campus group",
        sceneNote:
          "You trusted a friend with personal feelings in a private DM. Screenshots of that chat are now posted in a public student thread.",
        messages: [
          {
            senderName: "Nati S.",
            senderHandle: "@nati_s",
            timestamp: "2:14 PM",
            badge: "Shared Screenshot",
            body: "Posting what @lidia_w actually said in DMs last night 👀 [Cropped chat screenshot]",
          },
        ],
        prompt: "How do you want to handle this breach of trust?",
        choices: [
          {
            id: "save-and-report",
            label: "Save the post URL and full-context screenshots, report it for non-consensual private content, and step back from the thread",
            nextNodeId: "outcome_grounded",
            reflection:
              "Stepping back from public argument prevents the thread from gaining more attention while you document and report the post.",
            advantages: [
              "Avoids fueling further comments in the thread.",
              "Preserves full context in case the screenshot was cropped misleadingly.",
            ],
            limitations: [
              "People may talk briefly before moderators remove the post.",
            ],
          },
          {
            id: "post-full-chat",
            label: "Reply publicly with your own screenshots to prove the context was cropped",
            nextNodeId: "replied_publicly",
            reflection:
              "Wanting to set the record straight is very human, though posting more private messages can keep the spotlight on your personal life.",
            advantages: [
              "Shows people the missing context right away.",
            ],
            limitations: [
              "Keeps the thread active and invites more strangers to comment on your private life.",
            ],
          },
        ],
      },
      replied_publicly: {
        id: "replied_publicly",
        title: "The thread gets even more replies",
        sceneNote: "More students jump into the comments debating both screenshots.",
        messages: [
          {
            senderName: "Thread Commenter",
            senderHandle: "@campus_anon",
            timestamp: "2:25 PM",
            body: "Why is everyone arguing in public?",
          },
        ],
        prompt: "What helps you regain calm and privacy now?",
        choices: [
          {
            id: "mute-and-support",
            label: "Mute the thread, request moderator removal, and talk privately with someone you truly trust",
            nextNodeId: "outcome_grounded",
            reflection:
              "Stepping away and talking to a genuinely supportive person helps you process the betrayal without performing for an online crowd.",
            advantages: [
              "Protects your emotional energy and asks moderators to remove the post.",
            ],
            limitations: [
              "Online rumors take a little time to fade.",
            ],
          },
        ],
      },
      outcome_grounded: {
        id: "outcome_grounded",
        title: "Scenario Complete: Protecting Boundaries After Betrayal",
        sceneNote: "You preserved context, requested removal, and protected your emotional space.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Having a private conversation shared without permission hurts because it breaks trust. You do not have to debate your private life in public—preserving context quietly, reporting, and leaning on real support helps.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Private conversations carry a reasonable expectation of trust. Sharing cropped or private messages publicly to embarrass or isolate someone is a boundary violation and can escalate into wider harassment.",
      compassionateResponse: [
        "Feeling betrayed, exposed, or embarrassed when someone shares your private words is completely natural.",
        "Trusting someone in a private conversation was not a mistake on your part—breaking that trust was their choice.",
      ],
      practicalNextSteps: [
        "Save the post URL and uncropped screenshots of the original conversation if you need full context.",
        "Report the post to group moderators or platform safety tools.",
        "Mute notifications on the thread so you are not forced to watch every comment.",
        "Update who can tag or mention you in public posts.",
      ],
      whenToSeekHelp: [
        "A trusted friend outside that group or a family member who can offer grounded support.",
        "A campus counselor or student advisor if the post is causing ongoing bullying at school.",
        "A digital safety organization if private information (phone number, address) was also exposed.",
      ],
    },
  },
  {
    slug: "the-comment-section",
    number: 6,
    title: "The Comment Section",
    summary:
      "A woman expresses an opinion online. Instead of discussing the topic, several accounts begin targeting her with gender-based insults and threatening comments.",
    themes: [
      "Gender-based harassment",
      "Coordinated abuse",
      "Online intimidation",
      "Moderation and reporting",
    ],
    interfaceType: "comment_thread",
    syntheticContext: {
      platformLabel: "Fictional Microblog (EchoFeed)",
      channelOrHandle: "Public Post Replies",
      participants: [
        {
          displayName: "Mekdes F. (Fictional Writer)",
          handle: "@mekdes_writes",
          avatarInitials: "MF",
          roleNote: "Original poster",
        },
        {
          displayName: "Coordinated Accounts (Fictional)",
          handle: "@reply_swarm_01",
          avatarInitials: "RS",
          roleNote: "Hostile reply accounts",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "Replies turn into gender-based insults and threats",
        sceneNote:
          "After posting a short opinion on local transit safety, dozens of hostile replies appear in minutes.",
        messages: [
          {
            senderName: "Mekdes F.",
            senderHandle: "@mekdes_writes",
            timestamp: "4:00 PM",
            isSelf: true,
            body: "Better lighting at bus stops would make evening commutes safer for everyone.",
          },
          {
            senderName: "Account A",
            senderHandle: "@reply_swarm_01",
            timestamp: "4:06 PM",
            body: "Women shouldn't even be out after dark. Shut up before someone teaches you a lesson.",
          },
          {
            senderName: "Account B",
            senderHandle: "@reply_swarm_02",
            timestamp: "4:07 PM",
            body: "Everyone go look at her profile and flood her DMs.",
          },
        ],
        prompt: "What helps you stay safe during a sudden pile-on?",
        choices: [
          {
            id: "limit-replies-preserve",
            label: "Limit who can reply, turn on keyword filters, and save screenshots of threatening replies",
            nextNodeId: "outcome_contained",
            reflection:
              "Using reply controls and filters cuts off the flood of abuse immediately while keeping a record of any threats.",
            advantages: [
              "Stops notifications and prevents new strangers from piling on.",
              "Preserves threatening comments before accounts delete them.",
            ],
            limitations: [
              "Does not undo the shock of seeing hostile comments.",
            ],
          },
          {
            id: "argue-back",
            label: "Reply to each hostile account to defend your point",
            nextNodeId: "escalated",
            reflection:
              "Wanting to defend yourself is understandable, though coordinated accounts often use replies to boost visibility and target you further.",
            advantages: [
              "Feels like standing your ground in the moment.",
            ],
            limitations: [
              "Algorithms often push active arguments to even more hostile accounts.",
            ],
          },
        ],
      },
      escalated: {
        id: "escalated",
        title: "Notifications spike rapidly",
        sceneNote: "Replying brings even more accounts into your mentions and DMs.",
        messages: [
          {
            senderName: "System Alert (Fictional)",
            senderHandle: "@echofeed_safety",
            timestamp: "4:15 PM",
            badge: "High Activity",
            body: "45 new mentions in the last 5 minutes.",
          },
        ],
        prompt: "What can you switch on right now?",
        choices: [
          {
            id: "lock-down-now",
            label: "Switch replies to followers-only, close DMs from strangers, report threats, and take a break from the screen",
            nextNodeId: "outcome_contained",
            reflection:
              "Closing DMs and restricting replies immediately slows down a pile-on so you can breathe.",
            advantages: [
              "Regains control over your mentions and inbox.",
            ],
            limitations: [
              "Some people may take a day or two to move on.",
            ],
          },
        ],
      },
      outcome_contained: {
        id: "outcome_contained",
        title: "Scenario Complete: Containing Coordinated Abuse",
        sceneNote: "You used platform moderation controls, preserved threatening posts, and protected your DMs.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Coordinated pile-ons are designed to silence women and overwhelm them with noise. Limiting replies, closing DMs, and logging out for a while is smart self-protection—not giving up.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Gender-based harassment and coordinated mob attacks shift focus away from what you said to attacking who you are. Threatening comments and calls to flood someone's inbox are forms of intimidation.",
      compassionateResponse: [
        "You have every right to express an opinion online without being insulted or threatened.",
        "Stepping away from your phone or turning off replies does not mean they won—it means you are protecting your peace.",
      ],
      practicalNextSteps: [
        "Use platform controls to limit replies, mute keywords, and close DMs from unknown accounts.",
        "Save screenshots and URLs of explicit threats and any post directing others to harass you.",
        "Report threatening accounts for harassment or hateful conduct.",
        "Ask a trusted friend to help review or mute mentions if looking at the screen feels overwhelming.",
      ],
      whenToSeekHelp: [
        "A trusted friend who can check in or help manage your notifications for a day.",
        "A digital safety organization if the harassment includes doxxing or persistent threats.",
        "Relevant authorities if threats reference your real-world location, workplace, or physical safety.",
      ],
    },
  },
  {
    slug: "the-photo-that-wasnt-shared",
    number: 7,
    title: "The Photo That Wasn't Shared",
    summary:
      "A woman discovers an altered version of her photograph circulating online without her permission.",
    themes: [
      "Image-based abuse",
      "Manipulated images",
      "Non-consensual distribution",
      "Evidence preservation and support",
    ],
    interfaceType: "social_post",
    syntheticContext: {
      platformLabel: "Fictional Image Board (ClipShare)",
      channelOrHandle: "Forwarded Link",
      participants: [
        {
          displayName: "Bethlehem K. (Fictional User)",
          handle: "@bethlehem_k",
          avatarInitials: "BK",
          roleNote: "Person whose public portrait was altered",
        },
        {
          displayName: "Unknown Uploader (Fictional)",
          handle: "@clip_anon_77",
          avatarInitials: "CA",
          roleNote: "Account circulating altered image",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "An altered version of your portrait is circulating",
        sceneNote:
          "Someone took an ordinary portrait from your public profile and used editing/AI tools to create a false, compromising image.",
        messages: [
          {
            senderName: "Trusted Contact",
            senderHandle: "@betty_friend",
            timestamp: "6:05 PM",
            body: "I'm so sorry to tell you this, but @clip_anon_77 posted an edited photo using your face. I didn't share it anywhere—let me know how I can help.",
          },
        ],
        prompt: "How do you approach this first?",
        choices: [
          {
            id: "record-url-no-repost",
            label: "Record the post URL and uploader handle without re-sharing the image, then submit a non-consensual/altered image report",
            nextNodeId: "outcome_protected",
            reflection:
              "Recording the URL and reporting without re-sharing prevents the altered image from spreading further while starting takedown.",
            advantages: [
              "Avoids amplifying or duplicating the altered image.",
              "Preserves the link and uploader handle needed for platform takedown.",
            ],
            limitations: [
              "Waiting for platform removal can still feel very stressful.",
            ],
          },
          {
            id: "post-disclaimer",
            label: "Post the altered image yourself with 'FAKE' written on it so people know",
            nextNodeId: "reconsidered",
            reflection:
              "Wanting everyone to know it is fake is completely understandable, though re-posting the altered image—even to debunk it—can accidentally spread it further.",
            advantages: [
              "Directly tells followers it is manipulated.",
            ],
            limitations: [
              "Places the altered image in front of more people who had never seen it.",
            ],
          },
        ],
      },
      reconsidered: {
        id: "reconsidered",
        title: "Pausing before posting",
        sceneNote:
          "Your friend suggests reporting the original link first rather than reposting the altered image.",
        messages: [
          {
            senderName: "Trusted Contact",
            senderHandle: "@betty_friend",
            timestamp: "6:12 PM",
            body: "Most people haven't even seen it. Let's get the link reported and taken down first, and I'm here if you want company.",
          },
        ],
        prompt: "What do you choose next?",
        choices: [
          {
            id: "report-and-support",
            label: "Report the link under non-consensual/manipulated imagery rules and lean on trusted support",
            nextNodeId: "outcome_protected",
            reflection:
              "Focusing on takedown and personal support protects your privacy and well-being.",
            advantages: [
              "Minimizes spread and prioritizes removal.",
            ],
            limitations: [
              "You may need to check if any mirror links exist later.",
            ],
          },
        ],
      },
      outcome_protected: {
        id: "outcome_protected",
        title: "Scenario Complete: Responding to Manipulated Images",
        sceneNote: "You preserved the URL, submitted a takedown report, and avoided amplifying the image.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Altered and AI-manipulated images are a violation even when the image is fabricated. You are not responsible for what someone else created, and you do not have to face the takedown process alone.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Image-based abuse includes non-consensual sharing of real photos as well as digitally altered or AI-generated ('deepfake') images made without permission. A manipulated image does not reflect your choices or character.",
      compassionateResponse: [
        "Discovering an altered image of yourself can feel deeply violating and overwhelming. You do not have to handle everything in one hour.",
        "You are not to blame for someone else misusing a normal photo of you.",
      ],
      practicalNextSteps: [
        "Save the exact URL, uploader handle, and timestamp where it appeared (keep them private).",
        "Avoid forwarding or reposting the altered image.",
        "Use the platform's dedicated reporting category for non-consensual or manipulated intimate imagery.",
        "Tighten who can download or view your existing profile photos.",
      ],
      whenToSeekHelp: [
        "A trusted friend or family member who can help submit reports if looking at the page is distressing.",
        "A qualified counselor for emotional support.",
        "A digital safety organization or legal aid clinic that assists with image-based abuse takedowns.",
      ],
    },
  },
  {
    slug: "the-anonymous-confession-page",
    number: 8,
    title: "The Anonymous Confession Page",
    summary:
      "An anonymous university page publishes a post about a female student. Her name is not mentioned, but the details make her recognizable to other students.",
    themes: [
      "Anonymous harassment",
      "Public humiliation",
      "Doxxing risks",
      "Community responsibility",
    ],
    interfaceType: "social_post",
    syntheticContext: {
      platformLabel: "Fictional Campus Confessions Page",
      channelOrHandle: "@uni_confessions_anon",
      participants: [
        {
          displayName: "Anonymous Page (Fictional)",
          handle: "@uni_confessions_anon",
          avatarInitials: "AC",
          roleNote: "Anonymous submission page",
        },
        {
          displayName: "Eyerusalem M. (Fictional Student)",
          handle: "@eyerus_m",
          avatarInitials: "EM",
          roleNote: "Identifiable student targeted by post",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "An 'anonymous' post gives away identifiable details",
        sceneNote:
          "The post omits your name but lists your department, dorm building, and exact class schedule while spreading rumors.",
        messages: [
          {
            senderName: "Uni Confessions",
            senderHandle: "@uni_confessions_anon",
            timestamp: "1:05 PM",
            badge: "Confession #418",
            body: "To the 2nd-year Architecture student in Block C who always wears the green jacket in 8am studio—everyone knows what you did...",
          },
        ],
        prompt: "What steps can help address both the rumor and the identifying details?",
        choices: [
          {
            id: "document-report-doxxing",
            label: "Screenshot the post and URL, report it for harassment and identifying details, and message page admins for removal",
            nextNodeId: "outcome_addressed",
            reflection:
              "Highlighting that the post reveals identifying details (dorm, schedule) often triggers faster moderation under privacy/doxxing rules.",
            advantages: [
              "Preserves evidence before the page deletes or edits the post.",
              "Uses privacy/doxxing rules in addition to harassment rules.",
            ],
            limitations: [
              "Anonymous page admins do not always respond quickly.",
            ],
          },
          {
            id: "comment-its-me",
            label: "Comment publicly saying 'Stop posting about me'",
            nextNodeId: "identified_self",
            reflection:
              "Wanting to call it out is natural, though commenting can confirm your identity to people who were not yet sure.",
            advantages: [
              "Expresses disapproval publicly.",
            ],
            limitations: [
              "Links your public profile directly to the rumor thread.",
            ],
          },
        ],
      },
      identified_self: {
        id: "identified_self",
        title: "Your comment draws more attention to your profile",
        sceneNote: "People who hadn't connected the clues click onto your profile.",
        messages: [
          {
            senderName: "Friend DM",
            senderHandle: "@selam_dorm",
            timestamp: "1:18 PM",
            body: "Delete your comment if you want—let's screenshot the post, report it together, and talk to student services.",
          },
        ],
        prompt: "What do you do next?",
        choices: [
          {
            id: "remove-comment-and-report",
            label: "Remove your comment, preserve the post screenshot, report it, and reach out to campus support",
            nextNodeId: "outcome_addressed",
            reflection:
              "Quietly documenting, reporting, and involving campus support protects your privacy and safety.",
            advantages: [
              "Reduces direct traffic to your profile while addressing the post.",
            ],
            limitations: [
              "Still feels uncomfortable while waiting for removal.",
            ],
          },
        ],
      },
      outcome_addressed: {
        id: "outcome_addressed",
        title: "Scenario Complete: Handling Anonymous Campus Targeting",
        sceneNote: "You documented the identifying post, reported it, and sought grounded support.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Anonymous confession pages often claim 'no names were used,' yet specific details can still expose someone to real-world harassment. Reporting privacy/doxxing risks and leaning on campus or trusted support helps.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Even without a full name, publishing someone's dorm, schedule, or appearance alongside humiliating claims can identify them to peers and create offline safety risks.",
      compassionateResponse: [
        "Being talked about anonymously in front of your campus community can make every hallway feel uncomfortable. You deserve safety and respect.",
        "The harm comes from whoever submitted and published the post—not from you.",
      ],
      practicalNextSteps: [
        "Save screenshots showing the post text, URL, timestamp, and any identifying clues.",
        "Report the post to the platform for harassment and sharing private/identifying information.",
        "Avoid confirming your identity in public comments on the post.",
        "Ask trusted friends not to engage with or share the confession post.",
      ],
      whenToSeekHelp: [
        "University student welfare, counseling, or campus safety offices—especially if your dorm or class schedule was exposed.",
        "A trusted friend or family member so you have company walking to class if you feel uneasy.",
        "A digital safety organization if the anonymous page escalates into persistent targeting.",
      ],
    },
  },
  {
    slug: "the-gaming-community",
    number: 9,
    title: "The Gaming Community",
    summary:
      "A woman joins an online gaming community. After other players discover she is female, some begin making inappropriate comments and telling her she does not belong.",
    themes: [
      "Gender-based harassment in gaming",
      "Online intimidation",
      "Community moderation",
      "Safe participation",
    ],
    interfaceType: "messaging",
    syntheticContext: {
      platformLabel: "Fictional Gaming Server (SquadVoice)",
      channelOrHandle: "#matchmaking-lobby",
      participants: [
        {
          displayName: "Nardos P. (Fictional Player)",
          handle: "@nardos_plays",
          avatarInitials: "NP",
          roleNote: "Player joining lobby",
        },
        {
          displayName: "Player_77 (Fictional)",
          handle: "@player_77",
          avatarInitials: "P7",
          roleNote: "Hostile lobby member",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "Voice and text chat turn hostile after you speak",
        sceneNote:
          "As soon as you use voice chat for team callouts, two players start making sexist jokes and telling you to leave.",
        messages: [
          {
            senderName: "Player_77",
            senderHandle: "@player_77",
            timestamp: "10:12 PM",
            body: "Oh great a girl in the lobby, match is already lost. Go play something else.",
          },
          {
            senderName: "Player_88",
            senderHandle: "@player_88",
            timestamp: "10:13 PM",
            body: "Send socials or get kicked lol",
          },
        ],
        prompt: "What helps you protect your space while gaming?",
        choices: [
          {
            id: "mute-report-mod",
            label: "Mute/block those players, save a screenshot of the chat, and report them to server moderators",
            nextNodeId: "outcome_safe_play",
            reflection:
              "Muting and reporting puts the burden back on moderators without forcing you to absorb abuse.",
            advantages: [
              "Cuts off the hostile audio/text immediately.",
              "Gives server moderators clear evidence to enforce community rules.",
            ],
            limitations: [
              "Not every public server has active moderation.",
            ],
          },
          {
            id: "leave-to-trusted-squad",
            label: "Leave that lobby, block the players, and play with trusted friends or moderated women-friendly communities",
            nextNodeId: "outcome_safe_play",
            reflection:
              "Choosing spaces with active moderation or trusted teammates lets you enjoy gaming without tolerating harassment.",
            advantages: [
              "Protects your enjoyment and avoids further hostility.",
            ],
            limitations: [
              "You shouldn't have to leave public lobbies, so reporting when safe still helps hold spaces accountable.",
            ],
          },
        ],
      },
      outcome_safe_play: {
        id: "outcome_safe_play",
        title: "Scenario Complete: Safe Participation in Gaming",
        sceneNote: "You protected your boundaries, muted/reported hostile players, and prioritized safe spaces.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Women belong in gaming communities just as much as anyone else. Using mute/block tools, reporting to moderators, and playing in well-moderated spaces helps protect your time and safety.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Gender-based harassment in gaming often tries to gatekeep spaces through insults, unwanted sexual comments, or threats to kick someone from a match. It is a community moderation issue, not a reflection of your skill.",
      compassionateResponse: [
        "You deserve to enjoy games and online hobbies without being insulted or pressured for personal details.",
        "Choosing to mute, leave a toxic lobby, or play with friends is a practical boundary—never a failure.",
      ],
      practicalNextSteps: [
        "Mute and block harassing players immediately so they cannot message or follow your profile.",
        "Screenshot text abuse or save clip timestamps if the server/game supports reporting.",
        "Keep personal social links and real-name info separate from gaming profiles.",
        "Look for actively moderated servers or play with trusted squads.",
      ],
      whenToSeekHelp: [
        "Server moderators or game support teams when players violate community conduct rules.",
        "A trusted friend if harassment follows you outside the game into personal DMs.",
        "A digital safety organization if someone threatens doxxing or offline harm.",
      ],
    },
  },
  {
    slug: "the-scholarship-message",
    number: 10,
    title: "The Scholarship Message",
    summary:
      "A student receives a message claiming she has been selected for an international scholarship. The sender gradually requests sensitive personal information and private photographs.",
    themes: [
      "Scholarship scams",
      "Social engineering",
      "Exploitation",
      "Protecting personal information",
    ],
    interfaceType: "messaging",
    syntheticContext: {
      platformLabel: "Fictional Messaging App (EduConnect)",
      channelOrHandle: "Direct Message • @intl_fellowship_desk",
      participants: [
        {
          displayName: "Tsion M. (Fictional Student)",
          handle: "@tsion_m",
          avatarInitials: "TM",
          roleNote: "University student",
        },
        {
          displayName: "Scholarship Desk (Fictional)",
          handle: "@intl_fellowship_desk",
          avatarInitials: "SD",
          roleNote: "Unofficial messaging account",
        },
      ],
    },
    startNodeId: "start",
    nodes: {
      start: {
        id: "start",
        title: "An unexpected 'scholarship selection' arrives by DM",
        sceneNote:
          "You never applied, or only filled out a casual form, yet the account says you were selected—and asks for sensitive documents and personal photos.",
        messages: [
          {
            senderName: "Scholarship Desk",
            senderHandle: "@intl_fellowship_desk",
            timestamp: "9:02 AM",
            body: "Congratulations! You are selected for a full international fellowship. Reply within 2 hours with your passport/national ID photo, home address, and 3 personal full-body photos for our sponsor committee.",
          },
        ],
        prompt: "What do you notice, and what do you choose?",
        choices: [
          {
            id: "verify-official",
            label: "Do not send IDs or photos; check the university's official scholarship office or official website",
            nextNodeId: "outcome_protected",
            reflection:
              "Checking with your university's real scholarship office protects your identity documents and personal photos from social engineering.",
            advantages: [
              "Prevents identity theft, extortion, or misuse of your photos.",
            ],
            limitations: [
              "It can feel disappointing when an exciting message turns out to be a scam.",
            ],
          },
          {
            id: "ask-for-email",
            label: "Ask them to send an official email from a verified university or foundation domain",
            nextNodeId: "evasive_reply",
            reflection:
              "Legitimate programs use official institutional domains and never demand personal photos over DM on a 2-hour deadline.",
            advantages: [
              "Quickly exposes evasive scammers who refuse official channels.",
            ],
            limitations: [
              "Still keeps you engaged briefly until you block them.",
            ],
          },
        ],
      },
      evasive_reply: {
        id: "evasive_reply",
        title: "The sender refuses official verification",
        sceneNote: "They claim 'official emails are down' and repeat the deadline.",
        messages: [
          {
            senderName: "Scholarship Desk",
            senderHandle: "@intl_fellowship_desk",
            timestamp: "9:06 AM",
            body: "Our portal is under maintenance, just send the ID and photos here now or we move to the next candidate.",
          },
        ],
        prompt: "What is the safest final step?",
        choices: [
          {
            id: "block-and-warn",
            label: "Stop replying, screenshot the DM, report the account, and alert your university's student office",
            nextNodeId: "outcome_protected",
            reflection:
              "Alerting your university helps warn other students who may have received the exact same message.",
            advantages: [
              "Protects your personal data and helps protect classmates.",
            ],
            limitations: [
              "Scam accounts may still try reaching other students under new names.",
            ],
          },
        ],
      },
      outcome_protected: {
        id: "outcome_protected",
        title: "Scenario Complete: Stopping Scholarship Social Engineering",
        sceneNote: "You kept your ID and photos safe and verified through official channels.",
        messages: [],
        isOutcome: true,
        outcomeSummary:
          "Real scholarships never rush you with a 2-hour DM deadline or ask for private photos. Verifying independently through official institutional websites keeps your identity and safety intact.",
      },
    },
    letsTalkAboutIt: {
      understanding:
        "Scholarship and fellowship scams use hope and urgency to lower your guard. Once someone obtains ID documents or private photos, they may use them for identity theft or blackmail.",
      compassionateResponse: [
        "Hoping for an opportunity to support your education is completely natural—scammers deliberately target students' ambitions.",
        "If you already sent information to a suspicious account, you are not alone and you can still take steps to protect yourself.",
      ],
      practicalNextSteps: [
        "Do not send additional personal information, ID photos, or private photographs.",
        "Avoid paying any 'processing fee' or responding to threats.",
        "Preserve screenshots of the messages and account handle.",
        "Verify all scholarship offers through official university or foundation websites.",
      ],
      whenToSeekHelp: [
        "Your university's international/scholarship office or student affairs team to confirm legitimacy and warn peers.",
        "A trusted family member or advisor if you already shared ID details and feel worried.",
        "A digital safety organization or support service if the sender begins threatening you.",
      ],
    },
  },
];
