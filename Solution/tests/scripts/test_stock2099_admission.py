import copy
import hashlib
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts'))
import stock2099_admission as admission


class Stock2099AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.sha='a'*40
        self.env=dict(GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',GITHUB_REPOSITORY=admission.REPOSITORY,
            GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/'+admission.BRANCH,GITHUB_REF_TYPE='branch',
            GITHUB_ACTOR='lucianox777',GITHUB_TRIGGERING_ACTOR='lucianox777',GITHUB_REPOSITORY_OWNER='lucianox777',
            GITHUB_SHA=self.sha,GITHUB_WORKFLOW_SHA=self.sha,GITHUB_RUN_ID='123',GITHUB_RUN_ATTEMPT='1')
        self.inputs=dict(stock2099='true',causal_order='lower38-20k',expected_sha=self.sha)
        import json
        source=json.loads((Path(__file__).resolve().parents[2]/'docs/Fonte_Gold_Cpf_2099_20261215.txt').read_bytes())
        self.assertEqual({row['id']:hashlib.sha256(row['body'].encode()).hexdigest()
                          for row in source['comments']},admission.COMMENT_HASHES)
        body=source['body']
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(),admission.SOURCE_BODY_SHA256)
        self.issue=dict(body=body,number=2099,state='open')
        repo=dict(full_name=admission.REPOSITORY)
        self.pr=dict(number=2100,state='open',merged=False,head=dict(sha=self.sha,ref=admission.BRANCH,repo=repo),
                     base=dict(ref='master',sha='b'*40,repo=repo))
        self.master=dict(commit=dict(sha='b'*40),protected=True)
        self.checks=[dict(id=i,name=name,app=dict(slug='github-actions'),head_sha=self.sha,status='completed',conclusion='success')
                     for i,name in enumerate(sorted(admission.FAST),1)]
        self.runs=[dict(id=100+i,run_attempt=1,path=path,head_sha=self.sha,status='completed',conclusion='success')
                   for i,path in enumerate(sorted(admission.WORKFLOWS))]

    def admit(self):
        return admission.metadata(self.env,self.inputs,self.issue,self.pr,self.master,self.checks,self.runs,admission.COMMENT_HASHES)

    def test_exact_candidate_and_all_applicable_gates(self):
        proof=self.admit()
        self.assertEqual(proof['sha'],self.sha)
        self.assertEqual(set(proof['fastChecks']),admission.FAST)
        self.assertEqual(set(proof['workflowRuns']),admission.WORKFLOWS)

    def test_never_admits_master_fork_unprotected_base_or_merged_pr(self):
        for key,value in (('GITHUB_REF','refs/heads/master'),('RUNNER_ENVIRONMENT','self-hosted'),
                          ('GITHUB_TRIGGERING_ACTOR','outsider'),('GITHUB_SHA','c'*40)):
            saved=self.env.copy();self.env[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.admit()
            self.env=saved
        self.pr['merged']=True
        with self.assertRaises(ValueError):self.admit()
        self.pr['merged']=False;self.master['protected']=False
        with self.assertRaises(ValueError):self.admit()
        self.master['protected']=True;self.pr['head']['repo']=dict(full_name='other/fork')
        with self.assertRaises(ValueError):self.admit()

    def test_rejects_every_incompatible_mode_and_ambiguous_boolean(self):
        for key in ('stock2097','http_cohort_10k','incremental_1k','incremental_10k_orders','p3_causal','paired_processor',
                    'paired_2011','incremental_order_a_diagnostic','incremental_rank_diagnostic'):
            self.inputs[key]='true'
            with self.subTest(key=key),self.assertRaises(ValueError):self.admit()
            self.inputs.pop(key)
        for value in (1,None,'TRUE','0'):
            self.inputs['stock2099']=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.admit()

    def test_skipped_pending_failed_wrong_sha_or_missing_checks_are_not_success(self):
        for value in ('skipped','failure',None):
            rows=copy.deepcopy(self.checks);rows[0]['conclusion']=value
            with self.subTest(value=value),self.assertRaises(ValueError):
                admission.metadata(self.env,self.inputs,self.issue,self.pr,self.master,rows,self.runs,admission.COMMENT_HASHES)
        self.checks[0]['head_sha']='f'*40
        with self.assertRaises(ValueError):self.admit()

    def test_last_failure_cannot_be_hidden_behind_an_old_success(self):
        new=copy.deepcopy(self.runs[0]);new.update(id=999,conclusion='failure')
        self.runs.append(new)
        with self.assertRaises(ValueError):self.admit()
        self.runs.pop();self.runs.pop()
        with self.assertRaises(ValueError):self.admit()

    def test_source_drift_is_rejected_before_custody(self):
        self.issue['body']+='\n'
        with self.assertRaisesRegex(ValueError,'SOURCE'):self.admit()

    def test_source_comment_must_be_present_and_byte_authenticated(self):
        for identifier in admission.COMMENT_HASHES:
            for changed in (None,'0'*64):
                comments=admission.COMMENT_HASHES.copy()
                if changed is None: comments.pop(identifier)
                else: comments[identifier]=changed
                with self.subTest(identifier=identifier,changed=changed),self.assertRaisesRegex(ValueError,'SOURCE_COMMENTS'):
                    admission.metadata(self.env,self.inputs,self.issue,self.pr,self.master,self.checks,self.runs,comments)
        comments={**admission.COMMENT_HASHES,999:'0'*64}
        with self.assertRaisesRegex(ValueError,'SOURCE_COMMENTS'):
            admission.metadata(self.env,self.inputs,self.issue,self.pr,self.master,self.checks,self.runs,comments)


if __name__=='__main__':unittest.main()
