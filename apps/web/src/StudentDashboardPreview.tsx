import {useMemo} from 'react'
import StudentDashboard,{type Request} from './StudentDashboard'

/** Development-only visual QA. No requests, storage, real user data or credentials. */
export default function StudentDashboardPreview(){
 const request=useMemo<Request>(()=>{
  let profile={name:'Sample Student',email:'student@example.test',phone:'+44 7700 900123',university:'Example University',course:'Business Management',country:'United Kingdom'}
  let internships=[{id:1,programme:'ambassador',status:'active',created_at:'2026-10-01'},{id:2,programme:'content_creator',status:'completed',created_at:'2026-08-01'}]
  let tenancies=[{id:1,property_name:'Example Student Residence',city:'Kingston',room_type:'Ensuite',weekly_rent:185,move_in:'2027-01-15',tenancy_end:'2027-07-30',address:'Example Street',description:'Private ensuite room',status:'submitted'}]
  return async <T,>(path:string,options:RequestInit={}):Promise<T>=>{
   const body=typeof options.body==='string'?JSON.parse(options.body):{}
   let result:unknown
   if(path==='/api/me/overview')result={enquiries:[{id:1,property:'Example Student Residence',status:'booked',assigned_consultant:'Example consultant',created_at:'2026-10-10'},{id:2,property:'Example City Studios',status:'booked',assigned_consultant:null,created_at:'2026-11-15'}],cashback:[{enquiry_id:1,amount:100,currency:'GBP',status:'approved'},{enquiry_id:2,amount:50,currency:'GBP',status:'paid'},{enquiry_id:3,amount:25,currency:'GBP',status:'under_review'}]}
   else if(path==='/api/me/profile'){if(options.method==='PATCH')profile={...profile,...body};result=profile}
   else if(path==='/api/me/tenancies'){if(options.method==='POST'){const row={...body,id:Date.now(),status:'submitted'};tenancies=[row,...tenancies];result=row}else result=tenancies}
   else if(path==='/api/me/internships'){if(options.method==='POST'){const row={id:Date.now(),programme:body.programme,status:'submitted',created_at:new Date().toISOString()};internships=[...internships,row];result=row}else result=internships}
   else if(path==='/api/auth/change-password')throw new Error('Password updates are disabled in the design preview. Use the authenticated account for this action.')
   else throw new Error('Preview route unavailable.')
   return result as T
  }
 },[])
 return <StudentDashboard preview user={{id:0,name:'Sample Student',email:'student@example.test',role:'student'}} request={request} logout={()=>{window.location.href='/login'}}/>
}
