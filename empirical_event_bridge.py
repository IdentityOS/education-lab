"""Offline only. Translate generated first-response observations, not real rows.
Never sends network traffic. A first-response duration is not a lesson duration.
Only unambiguous single-attempt/no-hint observations get Caliper question events.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid5, NAMESPACE_URL
import json

CONTEXT='http://purl.imsglobal.org/ctx/caliper/v1p2'
ROOT='https://example.invalid/iel-offline'

def uid(*parts):
    return 'urn:uuid:'+str(uuid5(NAMESPACE_URL,json.dumps(parts,separators=(',',':'))))

def stamp(t):
    if t.tzinfo is None: raise ValueError('timezone required')
    return t.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')

@dataclass(frozen=True)
class Observation:
    correct:int
    first_response_ms:int
    hints:int
    attempts:int
    def __post_init__(self):
        if self.correct not in (0,1) or self.hints<0 or self.attempts<0: raise ValueError('invalid observation')
    def tuple(self): return (self.correct,self.first_response_ms,self.hints,self.attempts)
    @property
    def eligible(self): return self.first_response_ms>0 and self.hints==0 and self.attempts==1

def project(run_id, learner_id, sequence, observation, start):
    """Pure projection. Local fake identifiers only; no actual sandbox actor IDs."""
    actor=uid('local-learner',run_id,learner_id)
    app=uid('local-app'); attempt=uid(run_id,learner_id,sequence,'attempt')
    item=f'{ROOT}/questions/{uuid5(NAMESPACE_URL,json.dumps([run_id,learner_id,sequence]))}'
    def event(kind,action,t,obj,generated=None):
        e={'@context':CONTEXT,'id':uid(run_id,learner_id,sequence,kind,action),'type':kind,'actor':actor,'action':action,'object':obj,'eventTime':stamp(t),'edApp':app,'session':'urn:tag:auto-attach'}
        if generated is not None:e['generated']=generated
        return e
    if not observation.eligible:return []
    end=start+timedelta(milliseconds=observation.first_response_ms)
    return [event('AssessmentItemEvent','Started',start,{'id':item,'type':'AssessmentItem','name':'Synthetic question'}),event('AssessmentItemEvent','Completed',end,item,{'id':uid(run_id,learner_id,sequence,'response'),'type':'Response','attempt':{'id':attempt,'type':'Attempt','assignee':actor,'assignable':item,'startedAtTime':stamp(start),'endedAtTime':stamp(end)}}),event('GradeEvent','Graded',end,attempt,{'id':uid(run_id,learner_id,sequence,'score'),'type':'Score','scoreType':'QUESTION_RESULT','attempt':attempt,'maxScore':1,'scoreGiven':observation.correct})]

def recover(events):
    a,b,c=events
    if [e['action'] for e in events]!=['Started','Completed','Graded']:raise ValueError('bad order')
    attempt=b['generated']['attempt']; score=c['generated']
    if a['eventTime']!=attempt['startedAtTime'] or b['eventTime']!=attempt['endedAtTime'] or c['object']!=attempt['id'] or score['attempt']!=attempt['id'] or score['maxScore']!=1:raise ValueError('bad references')
    ms=round((datetime.fromisoformat(attempt['endedAtTime'].replace('Z','+00:00'))-datetime.fromisoformat(attempt['startedAtTime'].replace('Z','+00:00'))).total_seconds()*1000)
    if ms<=0:raise ValueError('bad timing')
    return Observation(score['scoreGiven'],ms,0,1)
