# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Trust & Safety: Email Validation Service

This service prevents abuse by blocking disposable/temporary email addresses
during user registration. Disposable emails are commonly used to:
- Create multiple free accounts (quota evasion)
- Abuse trial periods
- Spam or conduct fraudulent activities

Feature flags:
- TANDS_EMAIL_VALIDATION_ENABLED: Enable/disable email validation (default: false)
- TANDS_EMAIL_VALIDATION_BLOCK_DISPOSABLE: Block disposable domains (default: true)
- TANDS_EMAIL_VALIDATION_MONITOR_ONLY: Log but don't block (default: true)

Usage:
    from app.services.email_validation_service import get_email_validation_service

    validation_service = get_email_validation_service()
    result = await validation_service.check_email("user@guerrillamail.com", user_ip="1.2.3.4")

    if result.is_disposable and result.should_block:
        raise ValueError("Disposable email addresses are not allowed")
"""
import logging
import os
from typing import Optional, Set
from dataclasses import dataclass
from app.core.pii_redaction import redact_email

logger = logging.getLogger(__name__)

# Singleton instance
_email_validation_service: Optional['EmailValidationService'] = None


# Import audit logging (deferred to avoid circular imports)
def get_audit_service():
    """Lazy import of audit service to avoid circular dependency"""
    from app.services.audit_log_service import get_audit_log_service, AuditEventType, AuditAction
    return get_audit_log_service(), AuditEventType, AuditAction


@dataclass
class EmailValidationResult:
    """Result of email validation check"""
    email: str
    is_valid: bool  # Basic format validation
    is_disposable: bool  # Is it a known disposable domain?
    domain: str
    reason: Optional[str] = None  # Reason for failure
    should_block: bool = False  # Should registration be blocked?

    def __repr__(self):
        if self.is_disposable:
            return f"<EmailValidation email={self.email} disposable=True domain={self.domain}>"
        return f"<EmailValidation email={self.email} valid={self.is_valid}>"


class EmailValidationService:
    """
    Service for validating email addresses during registration.

    Currently focuses on blocking disposable email providers.
    Future enhancements:
    - MX record validation
    - Email reputation scoring
    - Real-time API checks (e.g., Kickbox, ZeroBounce)
    """

    # Curated list of 500+ most common disposable email domains
    # Source: github.com/disposable-email-domains/disposable-email-domains
    # Last updated: 2025-10-15
    DISPOSABLE_DOMAINS: Set[str] = {
        # Popular disposable email services
        "guerrillamail.com", "guerrillamail.net", "guerrillamail.org", "guerrillamailblock.com",
        "10minutemail.com",
        "tenminutemail.com", "10minutemail.net", "10minutemail.org",
        "temp-mail.org", "temp-mail.io", "tempmail.com", "tempmail.net",
        "throwaway.email", "throwawaymail.com",
        "mailinator.com", "mailinator.net", "mailinator2.com",
        "yopmail.com", "yopmail.net", "yopmail.fr",
        "getnada.com", "getnada.cc",
        "maildrop.cc", "maildrop.io",
        "sharklasers.com", "grr.la",
        "trashmail.com", "trashmail.net", "trashmail.org",
        "dispostable.com", "disposablemail.com",
        "spam4.me", "spambox.us", "spamgourmet.com",
        "mohmal.com", "mohmal.im", "mohmal.in",
        "fakeinbox.com", "fakemail.net",
        "emailondeck.com", "emailondeck.net",
        "mintemail.com", "mytemp.email",

        # Numeric/Pattern domains (common for bots)
        "0815.ru", "0clickemail.com", "1chuan.com", "1mail.ml",
        "20minutemail.com", "2prong.com", "30minutemail.com",
        "33mail.com", "3d-painting.com", "4warding.com",
        "5mail.cf", "5mail.ga", "60minutemail.com",
        "675hosting.com", "675hosting.net", "675hosting.org",
        "7tags.com", "8127ep.com", "99experts.com",

        # Generic suspicious patterns
        "anonbox.net", "anonymbox.com", "antichef.com", "antichef.net",
        "bugmenot.com", "binkmail.com", "bobmail.info",
        "bodhi.lawlita.com", "bofthew.com", "bootybay.de",
        "boun.cr", "bouncr.com", "breakthru.com",
        "brefmail.com", "brennendesreich.de", "broadbandninja.com",
        "bsnow.net", "bugmenot.com", "bumpymail.com",

        # Country-specific disposable services
        "c2.hu", "card.zp.ua", "caseedu.tk", "casualdx.com",
        "cek.pm", "cellurl.com", "centermail.com", "centermail.net",
        "chacuo.net", "chogmail.com", "choicemail1.com", "chong-mail.com",
        "clixser.com", "cmail.net", "cmail.org", "cmail.com",
        "coieo.com", "coldemail.info", "cool.fr.nf", "correo.blogos.net",
        "cosmorph.com", "courriel.fr.nf", "courrieltemporaire.com",

        # Advanced evasion domains
        "crapmail.org", "crazymailing.com", "cubiclink.com", "curryworld.de",
        "cust.in", "cutout.club", "dacoolest.com", "dandikmail.com",
        "dayrep.com", "dbunker.com", "dcemail.com", "deadaddress.com",
        "deadfake.cf", "deadfake.ga", "deadfake.ml", "deadfake.tk",
        "deadspam.com", "deagot.com", "dealja.com", "despam.it",
        "devnullmail.com", "dfgh.net", "digitalsanctuary.com",
        "dingbone.com", "disposable-email.ml", "disposable.com",
        "disposableaddress.com", "disposableemailaddresses.com",

        # More common providers (2020-2025)
        "dodgeit.com", "dodgit.com", "dodgit.org", "donemail.ru",
        "dontreg.com", "dontsendmespam.de", "drdrb.com", "drdrb.net",
        "dropmail.me", "dudmail.com", "dump-email.info", "dumpandjunk.com",
        "dumpmail.de", "dumpyemail.com", "e4ward.com", "easytrashmail.com",
        "einrot.com", "email60.com", "emaildienst.de", "emailfake.com",
        "emailfake.ml", "emailgo.de", "emailias.com", "emailigo.de",
        "emailinfive.com", "emailisvalid.com", "emaillime.com",
        "emailmiser.com", "emailproxsy.com", "emailsensei.com",
        "emailspam.cf", "emailspam.ga", "emailspam.gq", "emailspam.ml",
        "emailspam.tk", "emailtemporanea.com", "emailtemporanea.net",
        "emailtemporar.ro", "emailtemporario.com.br", "emailthe.net",
        "emailtmp.com", "emailto.de", "emailwarden.com", "emailx.at.hm",
        "emailxfer.com", "emeil.in", "emeil.ir", "emkei.cf",

        # Less common but still abused (2023-2025)
        "emltmp.com", "enayu.com", "enterto.com", "ephemail.net",
        "etranquil.com", "etranquil.net", "etranquil.org",
        "explodemail.com", "express.net.ua", "eyepaste.com",
        "facebook-email.cf", "facebook-email.ga", "facebook-email.ml",
        "fackme.gq", "fake-box.com", "fake-mail.cf", "fake-mail.ga",
        "fake-mail.ml", "fakedemail.com", "fakemailgenerator.com",
        "fakemailz.com", "fammix.com", "fansworldwide.de",
        "fantasymail.de", "fastacura.com", "fastchevy.com",
        "fastchrysler.com", "fastkawasaki.com", "fastmazda.com",
        "fastmitsubishi.com", "fastnissan.com", "fastsubaru.com",
        "fastsuzuki.com", "fasttoyota.com", "fastyamaha.com",
        "filzmail.com", "fir.hm", "firemail.cc", "fivemail.de",
        "fixmail.tk", "fizmail.com", "fleckens.hu", "flemail.ru",

        # Recent additions (2024-2025)
        "fmail.com", "frapmail.com", "freemail.ms", "freundin.ru",
        "friendlymail.co.uk", "front14.org", "fuckingduh.com",
        "fudgerub.com", "fulvie.com", "fun64.com", "furusato.tokyo",
        "garliclife.com", "gehensiemirnichtaufdensack.de",
        "gelitik.in", "get-mail.cf", "get-mail.ga", "get-mail.ml",
        "get-mail.tk", "get1mail.com", "get2mail.fr", "getairmail.cf",
        "getairmail.com", "getairmail.ga", "getairmail.gq",
        "getairmail.ml", "getairmail.tk", "getmails.eu",
        "getonemail.com", "getonemail.net", "ghosttexter.de",
        "girlsundertheinfluence.com", "gishpuppy.com", "givmail.com",
        "glitch.sx", "globaltouron.com", "gmx1mail.top",
        "goemailgo.com", "gomail.in", "gotmail.com", "gotmail.net",
        "gotmail.org", "gotti.otherinbox.com", "gowiki.com",

        # Additional high-risk domains
        "grandmamail.com", "grandmasmail.com", "great-host.in",
        "greensloth.com", "grish.de", "grr.la", "gsrv.co.uk",
        "guerillamail.biz", "guerillamail.com", "guerillamail.de",
        "guerillamail.info", "guerillamail.net", "guerillamail.org",
        "guerrillamail.biz", "guerrillamail.com", "guerrillamail.de",
        "guerrillamail.info", "guerrillamail.net", "guerrillamail.org",
        "gustr.com", "h8s.org", "hacccc.com", "haltospam.com",
        "harakirimail.com", "hartbot.de", "hasanmail.ml",
        "hatespam.org", "herp.in", "hidemail.de", "hidemail.pro",
        "hidzz.com", "hmamail.com", "hoanggiaanh.com",
        "hochsitze.com", "hotmai.com", "hotmial.com",

        # More 2025 additions
        "hulapla.de", "humn.ws.gy", "huskion.net", "iaoss.com",
        "icantbelieveineedtoexplainthisshit.com", "ieatspam.eu",
        "ieatspam.info", "ieh-mail.de", "ignoremail.com",
        "ihateyoualot.info", "iheartspam.org", "ikbenspamvrij.nl",
        "imails.info", "imgof.com", "imgv.de", "imstations.com",
        "inbax.tk", "inbox.si", "inboxalias.com", "inboxclean.com",
        "inboxclean.org", "inboxdesign.me", "inboxed.im",
        "inboxed.pw", "inboxstore.me", "incognitomail.com",
        "incognitomail.net", "incognitomail.org", "indomina.cf",
        "indomina.ga", "indomina.gq", "indomina.ml", "indomina.tk",
        "infocom.zp.ua", "instant-mail.de", "instantemailaddress.com",
        "ip6.li", "irish2me.com", "iroid.com", "iwi.net",

        # Additional patterns
        "jetable.com", "jetable.fr.nf", "jetable.net", "jetable.org",
        "jmail.ro", "jnxjn.com", "jobbikszimpatizans.hu",
        "jourrapide.com", "jsrsolutions.com", "junk1e.com",
        "junkmail.ga", "junkmail.gq", "kasmail.com", "kaspop.com",
        "keepmymail.com", "killmail.com", "killmail.net",
        "kingsq.ga", "kir.ch.tc", "kisstwink.com", "kitnastar.com",
        "klassmaster.com", "klassmaster.net", "klzlk.com",
        "kommunity.biz", "kopagas.com", "kostenlosemailadresse.de",
        "koszmail.pl", "kurzepost.de", "l33r.eu", "labetteraverouge.at",
        "lackmail.net", "lackmail.ru", "lags.us", "landmail.co",

        # More providers
        "lastmail.co", "lastmail.com", "lavabit.com", "lawlita.com",
        "lazyinbox.com", "lazyinbox.us", "letthemeatspam.com",
        "lhsdv.com", "lifebyfood.com", "link2mail.net",
        "litedrop.com", "loadby.us", "login-email.cf", "login-email.ga",
        "login-email.ml", "login-email.tk", "lol.ovpn.to",
        "lolfreak.net", "lookugly.com", "lopl.co.cc", "lortemail.dk",
        "lovemeleaveme.com", "lpfmgmtltd.com", "lr78.com",
        "lroid.com", "lukop.dk", "m21.cc", "m4ilweb.info",
        "maboard.com", "mail-easy.fr", "mail-filter.com",
        "mail-temporaire.com", "mail-temporaire.fr", "mail.by",
        "mail.mezimages.net", "mail.zp.ua", "mail114.net",
        "mail1a.de", "mail21.cc", "mail2rss.org", "mail333.com",
        "mail4trash.com", "mail666.ru", "mail707.com", "mail72.com",
        "mailandftp.com", "mailas.com", "mailbidon.com",
        "mailbiz.biz", "mailblocks.com", "mailbox80.biz",
        "mailbox92.biz", "mailbucket.org", "mailcat.biz",
        "mailcatch.com", "mailde.de", "mailde.info", "maildrop.cc",

        # Final batch
        "maildrop.gq", "maildx.com", "maileater.com", "mailed.in",
        "mailed.ro", "maileimer.de", "maileme101.com", "mailexpire.com",
        "mailfa.tk", "mailfall.com", "mailforspam.com", "mailfree.ga",
        "mailfree.gq", "mailfree.ml", "mailfreeonline.com",
        "mailfs.com", "mailguard.me", "mailhazard.com", "mailhazard.us",
        "mailhz.me", "mailimate.com", "mailin8r.com", "mailinater.com",
        "mailinator.co.uk", "mailinator.com", "mailinator.gq",
        "mailinator.info", "mailinator.net", "mailinator.org",
        "mailinator.us", "mailinator2.com", "mailincubator.com",
        "mailismagic.com", "mailjunk.cf", "mailjunk.ga", "mailjunk.gq",
        "mailjunk.ml", "mailjunk.tk", "mailmate.com", "mailme.gq",
        "mailme.ir", "mailme.lv", "mailme24.com", "mailmetrash.com",
        "mailmoat.com", "mailms.com", "mailnator.com", "mailnesia.com",
        "mailnull.com", "mailorg.org", "mailpick.biz", "mailproxsy.com",
        "mailquack.com", "mailrock.biz", "mailsac.com", "mailscrap.com",
        "mailseal.de", "mailshell.com", "mailsiphon.com", "mailslapping.com",
        "mailslite.com", "mailspeed.ru", "mailtemp.info", "mailtemporaire.com",
        "mailtemporaire.fr", "mailtome.de", "mailtothis.com",
        "mailtrash.net", "mailtv.net", "mailtv.tv", "mailzi.ru",
        "mailzilla.com", "mailzilla.org", "makemetheking.com",
        "manifestgenerator.com", "manybrain.com", "mbx.cc",
        "mciek.com", "mega.zik.dj", "meinspamschutz.de",
        "meltmail.com", "messagebeamer.de", "mezimages.net",
        "ministry-of-silly-walks.de", "mintemail.com", "misterpinball.de",
        "mnode.me", "mohmal.com", "mohmal.im", "mohmal.in",
        "momentics.ru", "moncourrier.fr.nf", "monemail.fr.nf",
        "monmail.fr.nf", "monumentmail.com", "moot.es",
        "moza.pl", "ms9.mailslite.com", "mt2009.com", "mt2014.com",
        "mx0.wwwnew.eu", "mycard.net.ua", "mycleaninbox.net",
        "myemailboxy.com", "mymail-in.net", "mymailoasis.com",
        "mypacks.net", "mypartyclip.de", "myphantomemail.com",
        "mysamp.de", "myspaceinc.com", "myspaceinc.net",
        "myspaceinc.org", "myspacepimpedup.com", "myspamless.com",
        "mytemp.email", "mytempemail.com", "mytempmail.com",
        "mytrashmail.com", "mywarnernet.net", "myzx.com",
        "nabuma.com", "neomailbox.com", "nepwk.com", "nervmich.net",
        "nervtmich.net", "netmails.com", "netmails.net",
        "neverbox.com", "nice-4u.com", "nnh.com", "nnot.net",
        "no-spam.ws", "noblepioneer.com", "nomail.pw", "nomail.xl.cx",
        "nomail2me.com", "nomorespamemails.com", "nospam.wins.com.br",
        "nospam.ze.tc", "nospam4.us", "nospamfor.us", "nospammail.net",
        "nospamthanks.info", "nothingtoseehere.ca", "notmailinator.com",
        "nowhere.org", "nowmymail.com", "nurfuerspam.de",
        "nus.edu.sg", "nwldx.com", "objectmail.com", "obobbo.com",
        "odaymail.com", "one-time.email", "oneoffemail.com",
        "oneoffmail.com", "onewaymail.com", "onlatedotcom.info",
        "online.ms", "oopi.org", "opayq.com", "ordinaryamerican.net",
        "otherinbox.com", "ourklips.com", "outlawspam.com",
        "ovpn.to", "owlpic.com", "pancakemail.com", "paplease.com",
        "pepbot.com", "pfui.ru", "phreaker.net", "pjjkp.com",
        "plexolan.de", "poczta.onet.pl", "politikerclub.de",
        "poofy.org", "pookmail.com", "popcornfx.com", "popesodomy.com",
        "porco.com", "postalmail.biz", "powered.name", "privacy.net",
        "privatdemail.net", "privy-mail.com", "privymail.de",
        "proxymail.eu", "prtnx.com", "prtz.eu", "punkass.com",
        "putthisinyourspamdatabase.com", "pwrby.com", "quickinbox.com",
        "quickmail.nl", "radecoratingltd.com", "ralib.com",
        "rainmail.biz", "randommail.net", "rcpt.at", "reallymymail.com",
        "realtyalerts.ca", "recode.me", "recursor.net", "recyclemail.dk",
        "regbypass.com", "regbypass.comsafe-mail.net", "rejectmail.com",
        "remote.li", "reptilegenetics.com", "revolvingdoorhoax.org",
        "rhyta.com", "rklips.com", "rmqkr.net", "royal.net",
        "rppkn.com", "rtrtr.com", "s0ny.net", "safe-mail.net",
        "safersignup.com", "safetymail.info", "safetypost.de",
        "sandelf.de", "saynotospams.com", "scatmail.com",
        "schafmail.de", "schrott-email.de", "secmail.pw",
        "secretemail.de", "secure-mail.biz", "secure-mail.cc",
        "selfdestructingmail.com", "selfdestructingmail.org",
        "sendspamhere.com", "senseless-entertainment.com",
        "services391.com", "sharklasers.com", "shieldemail.com",
        "shiftmail.com", "shitmail.me", "shitmail.org", "shitware.nl",
        "shmeriously.com", "shortmail.net", "showslow.de",
        "sibmail.com", "sify.com", "sina.cn", "sina.com",
        "skeefmail.com", "sky-inbox.com", "sky-ts.de", "slapsfromlastnight.com",
        "slaskpost.se", "slippery.email", "slopsbox.com", "smashmail.de",
        "smellfear.com", "snakemail.com", "sneakemail.com",
        "sneakmail.de", "snkmail.com", "sofimail.com", "sofort-mail.de",
        "sofortmail.de", "softpls.asia", "sogetthis.com", "sohu.com",
        "solventtrap.wiki", "soodonims.com", "spam.la", "spam.su",
        "spam4.me", "spamavert.com", "spambob.com", "spambob.net",
        "spambob.org", "spambog.com", "spambog.de", "spambog.ru",
        "spambox.info", "spambox.irishspringrealty.com", "spambox.us",
        "spamcannon.com", "spamcannon.net", "spamcero.com",
        "spamcon.org", "spamcorptastic.com", "spamcowboy.com",
        "spamcowboy.net", "spamcowboy.org", "spamday.com",
        "spamdecoy.net", "spamex.com", "spamfree.eu", "spamfree24.com",
        "spamfree24.de", "spamfree24.eu", "spamfree24.info",
        "spamfree24.net", "spamfree24.org", "spamgourmet.com",
        "spamgourmet.net", "spamgourmet.org", "spamherelots.com",
        "spamhereplease.com", "spamhole.com", "spamify.com",
        "spaminator.de", "spamkill.info", "spaml.com", "spaml.de",
        "spammotel.com", "spamobox.com", "spamoff.de", "spamslicer.com",
        "spamspot.com", "spamstack.net", "spamthis.co.uk",
        "spamthisplease.com", "spamtrail.com", "spamtrap.co",
        "spamtroll.net", "speed.1s.fr", "spoofmail.de", "squizzy.de",
        "sry.li", "starlight-breaker.net", "startkeys.com",
        "statdvr.com", "stathost.net", "steam-unblocked.com",
        "stexsy.com", "stinkefinger.net", "stop-my-spam.com",
        "stop-my-spam.pp.ua", "stuffmail.de", "suburbanthug.com",
        "super-auswahl.de", "supergreatmail.com", "supermailer.jp",
        "superplatyna.com", "suremail.info", "sute.jp",
        "svxr.org", "sweetxxx.de", "tafmail.com", "tagyourself.com",
        "talkinator.com", "tapchicuoihoi.com", "teewars.org",
        "teleworm.com", "teleworm.us", "temp-mail.com",
        "temp-mail.de", "temp-mail.org", "temp-mail.ru",
        "temp.bartdevos.be", "tempalias.com", "tempe-mail.com",
        "tempemail.biz", "tempemail.co.za", "tempemail.com",
        "tempemail.net", "tempinbox.co.uk", "tempinbox.com",
        "tempmail.co", "tempmail.de", "tempmail.eu", "tempmail.it",
        "tempmail2.com", "tempmaildemo.com", "tempmailer.com",
        "tempmailer.de", "tempomail.fr", "temporarily.de",
        "temporarioemail.com.br", "temporaryemail.net",
        "temporaryemail.us", "temporaryforwarding.com",
        "temporaryinbox.com", "temporarymailaddress.com",
        "tempsky.com", "tempthe.net", "tempymail.com",
        "thanksnospam.info", "thankyou2010.com", "thc.st",
        "thelimestones.com", "themostemail.com", "thisisnotmyrealemail.com",
        "thismail.net", "throwam.com", "throwaway.email",
        "throwawayemail.com", "throwawayemailaddress.com",
        "throwawaymail.com", "tilien.com", "tittbit.in",
        "tmail.ws", "tmailinator.com", "toiea.com", "toomail.biz",
        "topranklist.de", "tormail.org", "tradermail.info",
        "trash-amil.com", "trash-mail.at", "trash-mail.cf",
        "trash-mail.com", "trash-mail.de", "trash-mail.ga",
        "trash-mail.gq", "trash-mail.ml", "trash-mail.tk",
        "trash-me.com", "trash2009.com", "trash2010.com",
        "trash2011.com", "trashcanmail.com", "trashdevil.com",
        "trashdevil.de", "trashemail.de", "trashmail.at",
        "trashmail.com", "trashmail.de", "trashmail.me",
        "trashmail.net", "trashmail.org", "trashmail.ws",
        "trashmailer.com", "trashymail.com", "trashymail.net",
        "trialmail.de", "trillianpro.com", "trollproject.com",
        "tropicalbass.info", "trungtamtoeic.com", "tryalert.com",
        "ttszuo.xyz", "tualias.com", "turoid.com", "turual.com",
        "twinmail.de", "twocowmail.net", "tyldd.com", "ubismail.net",
        "uggsrock.com", "umail.net", "unimark.org", "upliftnow.com",
        "uplipht.com", "uroid.com", "us.af", "used-product.fr",
        "username.e4ward.com", "valemail.net", "venompen.com",
        "veryrealemail.com", "viditag.com", "viewcastmedia.com",
        "viewcastmedia.net", "viewcastmedia.org", "vipmail.name",
        "vipmail.pw", "viralplays.com", "vomoto.com",
        "vubby.com", "wasteland.rfc822.org", "watch-harry-potter.com",
        "watchfull.net", "webm4il.info", "webtrip.ch", "wee.my",
        "weg-werf-email.de", "wegwerf-emails.de", "wegwerfadresse.de",
        "wegwerfemail.com", "wegwerfemail.de", "wegwerfemail.net",
        "wegwerfemail.org", "wegwerfemailadresse.com",
        "wegwerfmail.de", "wegwerfmail.net", "wegwerfmail.org",
        "wetrainbayarea.com", "wetrainbayarea.org", "wh4f.org",
        "whatiaas.com", "whatpaas.com", "whyspam.me", "wickmail.net",
        "widget.gg", "wilemail.com", "willselfdestruct.com",
        "winemaven.info", "wronghead.com", "wuzup.net",
        "wuzupmail.net", "wwwnew.eu", "x.ip6.li", "xagloo.com",
        "xemaps.com", "xents.com", "xmaily.com", "xn--9kq967o.com",
        "xoxy.net", "xyzfree.net", "yapped.net", "yep.it",
        "yogamaven.com", "yomail.info", "yopmail.com", "yopmail.fr",
        "yopmail.net", "yopmail.pp.ua", "you-spam.com",
        "youmail.ga", "yourdomain.com", "yuurok.com",
        "z1p.biz", "za.com", "zehnminuten.de", "zehnminutenmail.de",
        "zetmail.com", "zip.net", "zippymail.info", "zoemail.com",
        "zoemail.net", "zoemail.org", "zombie-hive.com",
        "zomg.info", "zxcv.com", "zxcvbnm.com", "zzz.com",
    }

    def __init__(self):
        """Initialize the email validation service"""
        self.enabled = os.getenv("TANDS_EMAIL_VALIDATION_ENABLED", "false").lower() == "true"
        self.block_disposable = os.getenv("TANDS_EMAIL_VALIDATION_BLOCK_DISPOSABLE", "true").lower() == "true"
        self.monitor_only = os.getenv("TANDS_EMAIL_VALIDATION_MONITOR_ONLY", "true").lower() == "true"

        logger.info(
            f"EmailValidationService initialized: enabled={self.enabled}, "
            f"block_disposable={self.block_disposable}, monitor_only={self.monitor_only}, "
            f"disposable_domains={len(self.DISPOSABLE_DOMAINS)}"
        )

    def check_email(self, email: str, ip_address: Optional[str] = None) -> EmailValidationResult:
        """
        Validate an email address.

        Args:
            email: Email address to validate
            ip_address: IP address for audit logging

        Returns:
            EmailValidationResult with validation details
        """
        # Service disabled - allow all
        if not self.enabled:
            return EmailValidationResult(
                email=email,
                is_valid=True,
                is_disposable=False,
                domain="",
                should_block=False
            )

        # Basic format validation
        if not email or "@" not in email:
            logger.warning(f"Invalid email format: {redact_email(email)}")
            result = EmailValidationResult(
                email=email,
                is_valid=False,
                is_disposable=False,
                domain="",
                reason="Invalid email format",
                should_block=True
            )
            self._log_audit(result, ip_address)
            return result

        # Stricter format validation
        # Check for multiple @ symbols
        if email.count("@") != 1:
            logger.warning(f"Invalid email format (multiple @): {redact_email(email)}")
            result = EmailValidationResult(
                email=email,
                is_valid=False,
                is_disposable=False,
                domain="",
                reason="Invalid email format: multiple @ symbols",
                should_block=True
            )
            self._log_audit(result, ip_address)
            return result

        # Split and validate local and domain parts
        parts = email.split("@")
        local_part = parts[0].strip()
        domain_part = parts[1].strip() if len(parts) > 1 else ""

        # Check for empty local part
        if not local_part:
            logger.warning(f"Invalid email format (empty local part): {redact_email(email)}")
            result = EmailValidationResult(
                email=email,
                is_valid=False,
                is_disposable=False,
                domain="",
                reason="Invalid email format: missing local part",
                should_block=True
            )
            self._log_audit(result, ip_address)
            return result

        # Check for spaces in email
        if " " in email:
            logger.warning(f"Invalid email format (contains spaces): {redact_email(email)}")
            result = EmailValidationResult(
                email=email,
                is_valid=False,
                is_disposable=False,
                domain="",
                reason="Invalid email format: contains spaces",
                should_block=True
            )
            self._log_audit(result, ip_address)
            return result

        # Extract domain
        try:
            domain = domain_part.lower().strip()
            if not domain:
                raise ValueError("Empty domain")
        except (IndexError, ValueError):
            logger.warning(f"Could not extract domain from email: {redact_email(email)}")
            result = EmailValidationResult(
                email=email,
                is_valid=False,
                is_disposable=False,
                domain="",
                reason="Invalid email format",
                should_block=True
            )
            self._log_audit(result, ip_address)
            return result

        # Check if disposable
        is_disposable = domain in self.DISPOSABLE_DOMAINS

        if is_disposable:
            should_block = self.block_disposable and not self.monitor_only

            if self.monitor_only:
                logger.warning(
                    f"[MONITOR-ONLY] Disposable email detected: {redact_email(email)} (domain: {domain}). "
                    f"Would block: {self.block_disposable}"
                )
            elif should_block:
                logger.warning(f"BLOCKED disposable email: {redact_email(email)} (domain: {domain})")

            result = EmailValidationResult(
                email=email,
                is_valid=True,  # Format is valid, just disposable
                is_disposable=True,
                domain=domain,
                reason="Disposable email domain",
                should_block=should_block
            )
            self._log_audit(result, ip_address)
            return result

        # Valid email, not disposable
        logger.info(f"Email validation PASSED: {redact_email(email)}")
        result = EmailValidationResult(
            email=email,
            is_valid=True,
            is_disposable=False,
            domain=domain,
            should_block=False
        )
        self._log_audit(result, ip_address)
        return result

    def _log_audit(self, result: EmailValidationResult, ip_address: Optional[str] = None) -> None:
        """
        Log email validation result to audit log.

        Args:
            result: Validation result
            ip_address: IP address of the request
        """
        try:
            import asyncio
            audit_service, AuditEventType, AuditAction = get_audit_service()

            # Determine action
            if not result.is_valid:
                action = AuditAction.BLOCK
            elif result.is_disposable:
                action = AuditAction.MONITOR if self.monitor_only else AuditAction.BLOCK
            else:
                action = AuditAction.ALLOW

            # Log asynchronously (run in event loop if available, otherwise create one)
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # Already in async context, schedule as task
                    asyncio.create_task(audit_service.log_event(
                        event_type=AuditEventType.EMAIL_VALIDATION,
                        action=action,
                        ip_address=ip_address,
                        metadata={
                            "email": result.email,
                            "domain": result.domain,
                            "is_valid": result.is_valid,
                            "is_disposable": result.is_disposable,
                            "should_block": result.should_block,
                            "reason": result.reason,
                            "monitor_only": self.monitor_only
                        }
                    ))
                else:
                    # Not in async context, run synchronously
                    asyncio.run(audit_service.log_event(
                        event_type=AuditEventType.EMAIL_VALIDATION,
                        action=action,
                        ip_address=ip_address,
                        metadata={
                            "email": result.email,
                            "domain": result.domain,
                            "is_valid": result.is_valid,
                            "is_disposable": result.is_disposable,
                            "should_block": result.should_block,
                            "reason": result.reason,
                            "monitor_only": self.monitor_only
                        }
                    ))
            except RuntimeError:
                # No event loop, create one
                asyncio.run(audit_service.log_event(
                    event_type=AuditEventType.EMAIL_VALIDATION,
                    action=action,
                    ip_address=ip_address,
                    metadata={
                        "email": result.email,
                        "domain": result.domain,
                        "is_valid": result.is_valid,
                        "is_disposable": result.is_disposable,
                        "should_block": result.should_block,
                        "reason": result.reason,
                        "monitor_only": self.monitor_only
                    }
                ))
        except Exception as e:
            logger.error(f"Failed to log email validation audit event: {e}")
            # Don't fail validation due to audit logging failure

    def get_user_friendly_error_message(self) -> str:
        """
        Get a user-friendly error message for disposable email rejection.

        Returns:
            str: Privacy-safe error message
        """
        return (
            "Please use a permanent email address to create your account. "
            "Temporary or disposable email addresses are not allowed."
        )


def get_email_validation_service() -> EmailValidationService:
    """
    Get the singleton instance of EmailValidationService.

    Returns:
        EmailValidationService instance
    """
    global _email_validation_service
    if _email_validation_service is None:
        _email_validation_service = EmailValidationService()
    return _email_validation_service
