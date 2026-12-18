import React from 'react'
import {
  Box,
  Button,
  Drawer,
  DrawerBody,
  DrawerCloseButton,
  DrawerContent,
  DrawerFooter,
  DrawerHeader,
  DrawerOverlay,
  Heading,
  HStack,
  Icon,
  IconButton,
  List,
  ListItem,
  Text,
  useDisclosure,
  VStack,
} from '@chakra-ui/react'
import { HelpCircle, ExternalLink } from 'lucide-react'

/**
 * Right-side contextual help drawer.
 *
 * Props:
 *   title: string
 *   text: string | ReactNode
 *   definition: { term, body } optional
 *   examples: array of strings optional
 *   links: array of { href, label, external } optional
 */
export default function HelpPanel({
  title = 'Help',
  text,
  definition,
  examples = [],
  links = [],
  buttonLabel = 'Help',
}) {
  const { isOpen, onOpen, onClose } = useDisclosure()

  return (
    <>
      <IconButton
        aria-label={buttonLabel}
        icon={<Icon as={HelpCircle} boxSize={5} />}
        variant="outline"
        colorScheme="blue"
        onClick={onOpen}
        position="fixed"
        top={20}
        right={4}
        rounded="full"
        size="md"
        zIndex={10}
        shadow="md"
        bg="white"
      />
      <Drawer isOpen={isOpen} placement="right" onClose={onClose} size="sm">
        <DrawerOverlay />
        <DrawerContent>
          <DrawerCloseButton />
          <DrawerHeader borderBottomWidth="1px">
            <HStack>
              <Icon as={HelpCircle} color="blue.500" />
              <Text>{title}</Text>
            </HStack>
          </DrawerHeader>
          <DrawerBody>
            <VStack align="stretch" spacing={4} pt={2}>
              {text ? (
                <Box fontSize="sm" color="gray.700" lineHeight="tall">
                  {typeof text === 'string'
                    ? text.split('\n').map((p, i) => (
                        <Text key={i} mb={2} _last={{ mb: 0 }}>
                          {p}
                        </Text>
                      ))
                    : text}
                </Box>
              ) : null}

              {definition ? (
                <Box
                  borderWidth="1px"
                  borderColor="gray.200"
                  bg="gray.50"
                  rounded="md"
                  p={3}
                >
                  <Text fontSize="xs" fontWeight="semibold" textTransform="uppercase" color="gray.500">
                    {definition.term}
                  </Text>
                  <Text fontSize="sm" mt={1} color="gray.700">
                    {definition.body}
                  </Text>
                </Box>
              ) : null}

              {examples.length ? (
                <Box>
                  <Heading size="xs" textTransform="uppercase" color="gray.500" mb={2}>
                    Examples
                  </Heading>
                  <List spacing={1} styleType="disc" pl={5} fontSize="sm">
                    {examples.map((ex, i) => (
                      <ListItem key={i}>{ex}</ListItem>
                    ))}
                  </List>
                </Box>
              ) : null}

              {links.length ? (
                <Box>
                  <Heading size="xs" textTransform="uppercase" color="gray.500" mb={2}>
                    Learn more
                  </Heading>
                  <VStack align="stretch" spacing={1} fontSize="sm">
                    {links.map((l, i) => (
                      <HStack key={i} as="a" href={l.href} target={l.external ? '_blank' : undefined} rel={l.external ? 'noopener noreferrer' : undefined} color="blue.600" _hover={{ color: 'blue.700', textDecoration: 'underline' }}>
                        <Text>{l.label}</Text>
                        {l.external ? <Icon as={ExternalLink} boxSize={3} /> : null}
                      </HStack>
                    ))}
                  </VStack>
                </Box>
              ) : null}
            </VStack>
          </DrawerBody>
          <DrawerFooter borderTopWidth="1px">
            <Button variant="outline" onClick={onClose}>
              Close
            </Button>
          </DrawerFooter>
        </DrawerContent>
      </Drawer>
    </>
  )
}
