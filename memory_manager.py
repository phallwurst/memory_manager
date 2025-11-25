import uuid

from typing import Optional


class MemoryBlock:
    _start: int  # Starting index in the buffer
    _size: int  # Size of the memory block in bytes
    _total_size: int  # The total size of the chain of memory blocks that this block belongs to
    _allocated_size: int  # The size of the data currently stored in this block
    _id: uuid.UUID
    _root: bool
    _next_id: Optional[uuid.UUID] = None

    def __init__(self, start, size, total_size, root=True):
        self._start = start
        self._size = size
        self._total_size = total_size
        self._id = uuid.uuid4()
        self._root = root
        self._allocated_size = 0

    @property
    def start(self):
        return self._start

    @property
    def size(self):
        return self._size

    @property
    def total_size(self):
        return self._total_size

    @property
    def id(self):
        return self._id

    @property
    def root(self):
        return self._root

    @root.setter
    def root(self, is_root):
        self._root = is_root

    @property
    def next_id(self):
        return self._next_id

    @next_id.setter
    def next_id(self, next_block_id):
        self._next_id = next_block_id

    @property
    def allocated_size(self):
        return self._allocated_size

    @allocated_size.setter
    def allocated_size(self, allocated_size):
        self._allocated_size = allocated_size

    def write(self, data_to_write: str):
        """Write data to this memory block.

        Args:
            data_to_write: The data to write to this memory block.
        """
        write_size = min(len(data_to_write), self.size)

        # Simulate writing data by updating the allocated size
        self.allocated_size = write_size

        return write_size


class MemoryManager:
    _buffer_size: int
    _bytes_allocated: int
    _buffer = list  # memory buffer as a list of bytes
    _stored_blocks: dict[uuid.UUID, MemoryBlock]
    _stored_block_ids_by_start: dict[int, MemoryBlock]

    def __init__(self, buffer_size):
        """Initialize the memory manager with a contiguous buffer.

        Args:
            buffer_size: The total size of the memory buffer in bytes.
        """
        if not isinstance(buffer_size, int) or buffer_size <= 0:
            raise ValueError("Buffer size must be a positive integer")

        self._buffer_size = buffer_size
        self._bytes_allocated = 0
        self._buffer = [None] * buffer_size  # starting buffer is a list of Nones
        self._stored_blocks = {}
        self._stored_block_ids_by_start = {}

    @property
    def buffer_size(self):
        return self._buffer_size

    @property
    def bytes_allocated(self):
        return self._bytes_allocated

    @bytes_allocated.setter
    def bytes_allocated(self, size):
        if not isinstance(size, int) or size < 0:
            raise ValueError("Bytes stored must be a positive integer")

        self._bytes_allocated = size

    @property
    def buffer(self):
        return self._buffer

    @property
    def stored_blocks(self):
        return self._stored_blocks

    @property
    def stored_block_ids_by_start(self):
        return self._stored_block_ids_by_start

    @property
    def remaining_bytes(self):
        return self.buffer_size - self.bytes_allocated

    def _calculate_block_start(self, size):
        """Calculate the starting index for the next memory block.

        Returns:
            The starting index for the next memory block.
        """
        index_to_check = 0

        while index_to_check < self.buffer_size:
            # search until we find a spot in the buffer that is not occupied
            if self.stored_block_ids_by_start.get(index_to_check, None) is not None:
                # skip over any blocks that are already allocated to a block
                index_to_check = index_to_check + self.stored_blocks[self.stored_block_ids_by_start[index_to_check]].size

                continue

            break

        start_index = index_to_check
        end_index = None

        # search until we either run out of contiguous space or have enough space for the full size
        for possible_end_index in range(start_index, self.buffer_size):
            allocated_size = (possible_end_index - start_index) + 1

            if allocated_size == size or possible_end_index in self.stored_block_ids_by_start:
                end_index = possible_end_index

                # if we hit another block, back up one index to avoid overlap
                if possible_end_index in self.stored_block_ids_by_start:
                    end_index = possible_end_index - 1

                break

        if end_index is None:
            # something has gone wrong
            breakpoint()

        # return the start index and size if we found a valid block
        return start_index, (end_index - start_index) + 1

    def _allocate_blocks(self, size):
        """Allocate one or more memory blocks to satisfy the requested size.

        Args:
            size: The number of bytes to allocate from the buffer.
        """
        allocated_size = 0
        prev_block = None
        first_block = None

        while allocated_size < size:
            block_start, block_size = self._calculate_block_start(size - allocated_size)

            block = MemoryBlock(start=block_start, size=block_size, total_size=size, root=bool(prev_block is None))
            self.store_block(block)

            if first_block is None:
                first_block = block

            if prev_block is not None:
                prev_block.next_id = block.id

            prev_block = block

            allocated_size += block_size

        return first_block

    def store_block(self, block: MemoryBlock):
        """Store a memory block in the buffer and update the bytes stored.

        Args:
            block: The memory block to store.
        """
        self._stored_blocks[block._id] = block
        self._stored_block_ids_by_start[block._start] = block.id

    def alloc(self, size):
        """Allocate a block of memory with `malloc()` like semantics.

        Args:
            size: The number of bytes to allocate from the buffer.

        Returns:
            The allocated memory block.
        """
        if not isinstance(size, int) or size <= 0:
            raise ValueError("Block size must be a positive integer in bytes")

        if size > self.remaining_bytes:
            raise InsufficientMemoryException()

        block = self._allocate_blocks(size)
        self.bytes_allocated += size

        return block

    def free(self, block):
        """Free previously allocated memory block with `free()` like semantics.

        Args:
            block: A memory block previously returned by `alloc()`.
        """
        if block.id not in self.stored_blocks:
            raise MemoryBlockNotAvailableException()

        current_block = block

        while current_block is not None:
            self.stored_blocks.pop(current_block.id)
            self.stored_block_ids_by_start.pop(current_block.start)

            # a nice to have here would be to scrub the block's data from the buffer

            current_block = self.stored_blocks.get(current_block.next_id, None) if current_block.next_id else None

        self.bytes_allocated -= block.total_size

    def write(self, block: MemoryBlock, data: str):
        """Write data to a memory block.

        Args:
            block: The memory block to write data to.
            data: The data to write to the memory block.
        """
        if not isinstance(data, str):
            raise ValueError("Data stored must be a string")

        if len(data) == 0:
            raise NoDataToWriteException()

        if not block.root:
            raise NotARootMemoryBlockException()

        if len(data) > block.total_size:
            raise MemoryBlockSizeExceededException()

        if block.id not in self.stored_blocks:
            raise MemoryBlockNotAvailableException()

        data_to_write = data
        current_block = block

        while data_to_write:
            if not current_block:
                raise InsufficientMemoryException()

            block_allocated_size = current_block.write(data_to_write)

            written_data = data_to_write[0:block_allocated_size]
            self.buffer[current_block.start:current_block.start + block_allocated_size] = written_data

            data_to_write = data_to_write[block_allocated_size:]

            current_block = self.stored_blocks.get(current_block.next_id, None) if current_block.next_id else None

    def read(self, block: MemoryBlock):
        """Read data from a memory block.

        Args:
            block: The memory block to read data from.
        """
        if not block.root:
            raise NotARootMemoryBlockException()

        if block.id not in self.stored_blocks:
            raise MemoryBlockNotAvailableException()

        data_read = ""
        current_block = block

        while current_block is not None:
            allocated_size = current_block.allocated_size

            if allocated_size > 0:
                data_read += ''.join(self.buffer[current_block.start:current_block.start + allocated_size])

            current_block = self.stored_blocks.get(current_block.next_id, None) if current_block.next_id else None

        return data_read


class InsufficientMemoryException(Exception):
    message = "Insufficient memory available in buffer"


class MemoryBlockNotAvailableException(Exception):
    message = "Memory block not available"


class MemoryBlockSizeExceededException(Exception):
    message = "Data size exceeds allocated memory block size"


class NotARootMemoryBlockException(Exception):
    message = "Operation can only be performed on root memory blocks"


class NoDataToWriteException(Exception):
    message = "No data provided to write"
