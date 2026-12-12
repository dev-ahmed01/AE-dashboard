import React from 'react'
import {createRoot} from 'react-dom/client'
import App from './App'
import './styles.css'
import './admin-workspace.css'
import './student-design-tokens.css'
import './account-auth.css'
// Number inputs must not change value when scrolling the admin workspace.
// Blur only a focused native number input before its wheel default action; page scrolling stays enabled.
document.addEventListener('wheel',event=>{
 const target=document.activeElement
 if(target instanceof HTMLInputElement&&target.type==='number'&&target.closest('.category-shell,.accom-editor-shell,.ae-room-editor-overlay')&&event.target instanceof Node&&target.contains(event.target))target.blur()
},{capture:true,passive:true})
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>)
