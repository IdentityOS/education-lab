"""External IEL plugin for comparisons of measured actions. Never fabricates scores."""
import csv
import hashlib
import math
from pathlib import Path
from statistics import fmean

from workbench.native import PINNED_SDK_COMMIT
from research.sb03.sdk_check import verified_backend
from workbench.runs import canonical_sha256

HERE=Path(__file__).resolve().parent
FILES=[Path(__file__),HERE/'actions.psv',HERE.parent/'sb01/questions.psv',HERE/'sdk_check.py']
def registry():
    with FILES[1].open() as f:
        rows=list(csv.DictReader(f,delimiter='|'))
    with FILES[2].open() as f:
        questions={r['id']:r for r in csv.DictReader(f,delimiter='|') if r['test'].startswith('!')}
    if len(rows)!=45 or {r['case'] for r in rows}!=set(questions):
        raise ValueError('SB01 coverage mismatch')
    return {r['case']:dict(r,question=questions[r['case']]['question']) for r in rows}


def validate(rows):
    if not isinstance(rows,list):
        raise ValueError('Expected a list of arm pairs')
    specs=registry()
    seen=set()
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'case','study','contrast','context','measure','a','b'}:
            raise ValueError('Invalid comparison fields')
        spec=specs.get(r['case'])
        if not spec or r['measure']!=spec['measure'] or r['context'] not in spec['contexts'].split(','):
            raise ValueError('Case, context or endpoint mismatch')
        key=(r['case'],r['context'],r['study'],r['contrast'])
        if not all(isinstance(x,str) and x.strip() for x in key) or key in seen:
            raise ValueError('Invalid or duplicated comparison')
        seen.add(key)
        for side,action in [('a','left'),('b','right')]:
            x=r[side]
            if not isinstance(x,dict) or set(x)!={'action','mean'} or x['action']!=spec[action]:
                raise ValueError('Arm orientation or action mismatch')
            v=x['mean']
            if type(v) not in (int,float) or not math.isfinite(v):
                raise ValueError('Invalid mean')
            m=r['measure']
            if m.endswith(('accuracy','fraction','rate')) or m=='completion':
                if not 0<=v<=1:
                    raise ValueError('Proportion outside [0,1]')
            elif m.endswith('_change'):
                if not -1<=v<=1:
                    raise ValueError('Change outside [-1,1]')
            elif v<0:
                raise ValueError('Negative count, duration or scale')


def summarize(rows):
    validate(rows)
    results={}
    for case,spec in registry().items():
        result={}
        for context in spec['contexts'].split(','):
            groups={}
            for row in rows:
                if (row['case'],row['context'])==(case,context):
                    groups.setdefault(row['study'],[]).append(row['a']['mean']-row['b']['mean'])
            if groups:
                result[context]=dict(studies=len(groups),contrasts=sum(map(len,groups.values())),
                                     difference=fmean(fmean(g) for g in groups.values()))
        results[case]=dict(measure=spec['measure'],by_context=result,
                           missing=sorted(set(spec['contexts'].split(','))-result.keys()))
    return results


class Actions:
    plugin_id='action-evidence'
    api_version='1'
    version='1.0.0'
    title='SB03 cognitive action comparisons'
    description='Compare measured outcomes for distinct study, recall, guidance and other actions.'
    evidence_class='Descriptive aggregate comparisons, no causal or clinical validation'
    not_human_validation=True
    limitations=['A missing measurement is unknown. Actions are design labels, not verified mental states.',
                 'No pooling across endpoints or automatic inference. Use approved public aggregates only.']
    arms={'A':'registered first action','B':'registered comparator'}
    outcomes=['difference']
    option_fields=[]

    def code_hashes(self):
        return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES}

    def default_protocol(self,study_id,title,description,options):
        if set(options)-{'development','confirmation','source'}:
            raise ValueError('Unexpected option')
        d=options.get('development',[])
        c=options.get('confirmation',[])
        validate(d)
        validate(c)
        if {x['study'] for x in d}&{x['study'] for x in c}:
            raise ValueError('Study overlaps splits')
        source=options.get('source','')
        if (d or c) and (not isinstance(source,str) or not source.strip()):
            raise ValueError('Cite the source of all aggregates')
        return dict(study_id=study_id,title=title,description=description,options=options,
                    evidence_class=self.evidence_class,actions=registry(),pin=PINNED_SDK_COMMIT)

    def validate_protocol(self,protocol,*,require_frozen=False):
        ref=self.default_protocol(*(protocol[k] for k in ['study_id','title','description','options']))
        if require_frozen:
            ref.update(frozen_at=protocol['frozen_at'],code_sha256=self.code_hashes())
        if protocol!=ref:
            raise ValueError('Protocol or code mismatch')
        return protocol

    def freeze_protocol(self,protocol,frozen_at):
        return dict(self.validate_protocol(protocol),frozen_at=frozen_at,code_sha256=self.code_hashes())

    def run_split(self,protocol,split,*,store_root,protocol_path=None,progress=None):
        self.validate_protocol(protocol,require_frozen=True)
        if split not in ('development','confirmation'):
            raise ValueError('Unknown split')
        backend=verified_backend()
        key='action-evidence-'+split
        data=dict(protocol=canonical_sha256(protocol),rows=protocol['options'].get(split,[]),
                  actions=protocol['actions'])
        db=backend(root_dir=str(store_root))
        if db.load(key,'latest'):
            raise ValueError('Use a new store')
        sid=db.save_snapshot(key,data)
        saved=backend(root_dir=str(store_root)).load(key,'snapshot:'+sid)['data']
        if canonical_sha256(saved)!=canonical_sha256(data):
            raise ValueError('Snapshot mismatch')
        scores=summarize(saved['rows'])
        return dict(split=split,results=scores,recorded=len(saved['rows']),outcomes=self.outcomes,
                    protocol_sha256=saved['protocol'],code_sha256=self.code_hashes(),
                    evidence_class=self.evidence_class,not_human_validation=True)

    def build_report(self,result,protocol,run_meta):
        lines=['# Cognitive action evidence','',*self.limitations,'',
               'Differences are A minus B in original units, equally weighted by study.',
               '',f"Source supplied by analyst: {protocol['options'].get('source') or 'none'}",'']
        for cid,item in result['results'].items():
            spec=protocol['actions'][cid]
            lines.append(f"## {cid} {spec['left']} versus {spec['right']}")
            for ctx,row in item['by_context'].items():
                lines.append(f"{ctx} ({item['measure']}): {row['difference']:.6f} across {row['studies']} studies.")
            if item['missing']:
                lines.append('Missing contexts: '+', '.join(item['missing']))
            lines.append('')
        return '\n'.join(lines)+'\n'

PLUGIN=Actions()
