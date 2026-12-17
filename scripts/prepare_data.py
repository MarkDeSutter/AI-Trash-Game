import json
from pathlib import Path
root=Path(__file__).resolve().parent
q=json.loads((root/'data/quiz_original.json').read_text(encoding='utf-8'))
q[0]['q']='What does LEED stand for, and why does it matter for sustainable buildings?'
q[0]['exp']='LEED stands for Leadership in Energy and Environmental Design. It is a widely used green-building rating system that recognizes sustainability features and practices.'
q[1]['exp']='Frey Hall earned LEED Platinum certification and includes energy-efficient features and an extensive vegetated roof.'
q[2]['c']='241,000 gallons'
q[2]['exp']='Schoenecker Center has a 241,000-gallon underground cistern to collect rainwater for reuse. This is less than half the volume of a typical Olympic-size swimming pool.'
q[3]['exp']='Schoenecker Hall North has LEED Silver certification.'
q[4]['q']="What environmentally friendly feature is on Frey Hall's roof?"
q[4]['exp']='Frey Hall includes more than 8,000 square feet of vegetated roof area.'
q[5]['q']='What percentage of construction waste was recycled during the Schoenecker Center project?'
q[5]['exp']='The Schoenecker Center construction recycled 80% of its construction waste, supporting its LEED Gold certification.'
q[6]['exp']='Brady Hall was an early milestone in campus solar power: the first photovoltaic panels were installed there in 2012.'
q[7]['q']='Which sustainability strategies were part of the Anderson Student Center project?'
q[7]['c']="Reuse of materials from the O’Shaughnessy Hall demolition"
q[7]['exp']='Anderson Student Center earned LEED Gold, with sustainability strategies spanning energy, water conservation and material reuse.'
q[8]['q']='Which energy-research initiative has expanded near Owens Science Hall?'
q[8]['a']='Center for Microgrid Research'
q[8]['exp']='St. Thomas advances microgrid research through its Center for Microgrid Research and expansion facilities adjacent to Owens Science Hall. Microgrids improve electricity reliability and resiliency.'
q[9]['q']='What is the minimum LEED certification St. Thomas requires for newly constructed buildings over 25,000 square feet?'
q[9]['exp']='University policy requires at least LEED Silver certification for newly constructed buildings larger than 25,000 square feet.'
# Keep the chosen answers and option order identical across both quiz rounds.
for i, item in enumerate(q):
    item['id']=f'Q{i+1:02d}'
    assert item['ans'] in 'abcd'
(root/'data/quiz.json').write_text(json.dumps(q,indent=2,ensure_ascii=False),encoding='utf-8')
lessons={
    'Library':dict(heading='From curiosity to action',text='You are starting at the university library. LEED stands for Leadership in Energy and Environmental Design, a green-building rating system. St. Thomas commits to at least LEED Silver for newly constructed buildings over 25,000 square feet.',icon='📚'),
    'Anderson':dict(heading='Building with conservation in mind',text='Anderson Student Center earned LEED Gold certification. Its design and construction included water conservation, energy efficiency, and recycling or reuse of materials from the former O’Shaughnessy Hall.',icon='🌿'),
    'Schoenecker':dict(heading='Reusing water and resources',text='Schoenecker Center earned LEED Gold certification. Its underground rainwater cistern holds 241,000 gallons, and 80% of construction waste was recycled.',icon='🌿'),
    'OWS':dict(heading='Researching resilient electricity',text='The Center for Microgrid Research has expanded with facilities near Owens Science Hall. Microgrid research studies how electricity systems can be resilient and integrate distributed energy resources; its work includes partnerships with Xcel Energy.',icon='⚡'),
    'FreyHall':dict(heading='Green from top to bottom',text='Frey Hall earned LEED Platinum certification. It has more than 8,000 square feet of vegetated roof area as well as other energy-efficiency and recycled-content features.',icon='🌿'),
    'BradyHall':dict(heading='An early campus solar milestone',text='Brady Hall was the site of St. Thomas’s first photovoltaic solar panels, installed in 2012. Photovoltaic technology converts sunlight into electricity.',icon='☀️'),
    'LPArena':dict(heading='Sustainability in a new gathering space',text='The Lee & Penny Anderson Arena is listed in the campus sustainability dataset as LEED Silver. Sustainable building design aims to conserve energy and resources while supporting occupants.',icon='🌿'),
    'SchoeneckerHall':dict(heading='Sustainable campus housing',text='Schoenecker Hall North has LEED Silver certification, an example of applying sustainability standards to student residences.',icon='🌿'),
}
(root/'data/building_lessons.json').write_text(json.dumps(lessons,indent=2,ensure_ascii=False),encoding='utf-8')
