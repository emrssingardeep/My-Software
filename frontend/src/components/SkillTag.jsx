import React from 'react'
import { Icon, Tag, TagLabel, TagLeftIcon } from '@chakra-ui/react'
import { Headphones, BookOpen, PenTool, Mic } from 'lucide-react'

const META = {
  listening: { label: 'Listening', icon: Headphones, scheme: 'blue' },
  reading: { label: 'Reading', icon: BookOpen, scheme: 'green' },
  writing: { label: 'Writing', icon: PenTool, scheme: 'purple' },
  speaking: { label: 'Speaking', icon: Mic, scheme: 'orange' },
}

export default function SkillTag({ skill, showIcon = true, size = 'sm' }) {
  const meta = META[skill] || { label: skill || 'unknown', icon: null, scheme: 'gray' }
  const IconComp = meta.icon
  return (
    <Tag colorScheme={meta.scheme} size={size} borderRadius="full">
      {showIcon && IconComp ? <TagLeftIcon as={IconComp} /> : null}
      <TagLabel>{meta.label}</TagLabel>
    </Tag>
  )
}

export { META as SKILL_META }
