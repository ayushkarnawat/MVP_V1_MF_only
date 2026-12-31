from dataclasses import dataclass

from app.services.mira.registry import skill
from app.services.mira.schemas import Next, NextBlock
from app.services.mira.second_you import second_you, word
from app.services.mira.skills.base import Figure, MemberIn, SkillResult
from app.services.mira.skills.portfolio import pack_scope


@dataclass(frozen=True)
class SecondYouResult(SkillResult):
    blocks: tuple[NextBlock, ...]


@skill(key='portfolio.second_you',pack='portfolio',version=1,inputs=MemberIn,consent='mira',card='mf-overview-glance',
       covers='Compares recorded decisions with keeping the first SIP amount and never selling, only when asked.',
       examples=(('en','Show the other me'), ('en','What if I had kept my investments?'),
                 ('en','Compare my decisions with doing nothing'), ('en','How much did my sales change the outcome?'),
                 ('en','Show the first SIP amount comparison'), ('en','What if I had never sold?'),
                 ('en','Show my investment decisions so far'), ('en','Did changing my SIP amount help?'),
                 ('en','Compare my recorded path with keeping my funds'), ('en','Show the you who did nothing'),
                 ('hi-en','Agar maine kuch nahi badla hota?'), ('hi-en','Agar maine fund nahi becha hota?'),
                 ('hi-en','Purani SIP rakhta to kitna hota?'), ('hi-en','Mere faislon se kitna farak pada?'),
                 ('hi-en','Mera doosra raasta dikhao')))
def compare(ctx,q):
    scope=pack_scope(ctx,q)
    result=second_you(ctx,q.member_id)
    figures=tuple(Figure(key,value,'inr',scope.member_name,None,result.as_of) for key,value in
        (('you',result.you),('other_you',result.other),('difference',result.difference)) if value is not None)
    label=word('second_you.title',ctx.language)
    blocks=(NextBlock(type='next',style='foot',plain=label,items=[Next(label=label,
        do=dict(kind='sheet',sheet='second_you',id=str(q.member_id) if q.member_id else 'family'))]),) if figures else ()
    return SecondYouResult(figures,{},result.missing,'portfolio.second_you',{'nav':result.as_of} if result.as_of else {},'mf-overview-glance',blocks)

