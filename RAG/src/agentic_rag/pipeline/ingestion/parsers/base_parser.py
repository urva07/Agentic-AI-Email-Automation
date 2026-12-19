from abc import ABC, abstractmethod


class BaseParser(ABC):

    @abstractmethod
    def parse(self, file_content):
        """Parse file content and yield normalized documents."""